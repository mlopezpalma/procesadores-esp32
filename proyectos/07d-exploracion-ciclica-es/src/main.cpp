// Capítulo 7 — Exploración cíclica de entradas y salidas (07d).
// Un GPTimer a 1 ms despierta a la tarea de exploración, que en cada
// ciclo lee las entradas a una imagen, la filtra, ejecuta la lógica
// (tareas de 1, 10 y 100 ms) y escribe la imagen de salidas. loop()
// imprime cada segundo el tiempo de ciclo, el jitter y los desbordes.
// Órdenes por serie: «c 1500» añade 1500 µs de trabajo a cada ciclo
// (prueba de sobrecarga), «c 0» lo quita y «r» rearma tras una parada.
#include <Arduino.h>
#include <esp_task_wdt.h>
#include <esp_timer.h>
#include "exploracion_libro.h"

// Pulsadores de las entradas a GND (pull-up interno); LED con 330 Ω.
#if CONFIG_IDF_TARGET_ESP32
constexpr uint8_t PIN_E[4] = {23, 22, 21, 19};  // marcha, paro, E3, E4
constexpr uint8_t PIN_POT = 34;                 // ADC1_CH6 (entrada)
constexpr uint8_t PIN_S[4] = {18, 25, 26, 27};  // S1 a S4
constexpr uint8_t PIN_DIAG = 33;                // alto durante el ciclo
#elif CONFIG_IDF_TARGET_ESP32S3
constexpr uint8_t PIN_E[4] = {4, 5, 6, 7};
constexpr uint8_t PIN_POT = 1;                  // ADC1_CH0
constexpr uint8_t PIN_S[4] = {15, 16, 17, 18};
constexpr uint8_t PIN_DIAG = 8;
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr uint8_t PIN_E[4] = {5, 6, 7, 10};
constexpr uint8_t PIN_POT = 3;                  // ADC1_CH3
constexpr uint8_t PIN_S[4] = {0, 1, 4, 20};
constexpr uint8_t PIN_DIAG = 21;                // TX del UART0
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr uint8_t PIN_E[4] = {21, 22, 23, 3};
constexpr uint8_t PIN_POT = 2;                  // ADC1_CH2
constexpr uint8_t PIN_S[4] = {18, 19, 20, 7};
constexpr uint8_t PIN_DIAG = 6;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr uint8_t PIN_E[4] = {22, 14, 0, 1};
constexpr uint8_t PIN_POT = 2;                  // ADC1_CH1
constexpr uint8_t PIN_S[4] = {10, 11, 12, 13};
constexpr uint8_t PIN_DIAG = 4;
#endif

constexpr uint32_t PERIODO_US = 1000;           // ciclo de 1 ms
constexpr int64_t LIMITE_US = 10 * PERIODO_US;  // ciclo que para todo
constexpr UBaseType_t PRIO_EXPLORACION = 10;    // > loop() (1)
constexpr uint32_t TON_E3 = 200;          // 2 s en llamadas de 10 ms
constexpr uint16_t UMBRAL_ALTO = 2867;    // 70 % de 4095
constexpr uint16_t UMBRAL_BAJO = 2457;    // 60 % de 4095

// Imágenes del proceso: lo único que lee y escribe la lógica.
struct ImagenEntradas {
  uint8_t bits;  // bit i = entrada i activa, ya filtrada
  uint16_t pot;  // potenciómetro filtrado, de 0 a 4095
};
static ImagenEntradas ent;        // imagen de entradas del ciclo
static uint8_t subidas, bajadas;  // flancos de este ciclo
static uint8_t sal;               // imagen de salidas: bit i = S(i+1)
static uint16_t potBruto;         // última lectura sin filtrar

static TaskHandle_t tareaExploracion = nullptr;
static portMUX_TYPE cerrojo = portMUX_INITIALIZER_UNLOCKED;
static plc::EstadisticaCiclo est;       // la escribe la exploración
static volatile uint32_t cargaExtraUs = 0;  // la escribe loop()
static volatile bool parada = false;        // ciclo demasiado largo

// ISR del GPTimer: solo avisa a la tarea. El trabajo, fuera.
static void ARDUINO_ISR_ATTR tic() {
  BaseType_t despertar = pdFALSE;
  vTaskNotifyGiveFromISR(tareaExploracion, &despertar);
  portYIELD_FROM_ISR(despertar);
}

// Paso 1: todas las entradas físicas, seguidas, a una imagen bruta.
static uint8_t leeEntradas() {
  uint8_t bruto = 0;
  for (int i = 0; i < 4; i++) {
    if (digitalRead(PIN_E[i]) == LOW) bruto |= 1 << i;  // pulsado
  }
  potBruto = analogRead(PIN_POT);
  return bruto;
}

// Paso 2: filtra cada entrada y busca flancos en la imagen filtrada.
static void filtra(uint8_t bruto) {
  static plc::FiltroIguales<5> fMarcha;         // 5 iguales
  static plc::FiltroMayoria<5> fParo;           // mayoría de 5
  static plc::FiltroIntegrador<8, 6, 2> fE3, fE4;
  static plc::Exponencial<3> fPot;              // alfa = 1/8
  static bool primera = true;
  if (primera) fPot.inicia(potBruto);
  primera = false;
  uint8_t nueva = 0;
  nueva |= fMarcha.paso(bruto & 1) << 0;
  nueva |= fParo.paso(bruto & 2) << 1;
  nueva |= fE3.paso(bruto & 4) << 2;
  nueva |= fE4.paso(bruto & 8) << 3;
  subidas = nueva & ~ent.bits;  // 0 → 1 desde el ciclo anterior
  bajadas = ~nueva & ent.bits;  // 1 → 0
  ent.bits = nueva;
  ent.pot = fPot.paso(potBruto);
}

static void pon(int i, bool v) {  // escribe en la imagen, no en el pin
  sal = v ? (sal | 1 << i) : (sal & ~(1 << i));
}

// Paso 3: la lógica, repartida en tareas de 1, 10 y 100 ms.
static bool alarma = false;
static void tarea1ms() {
  bool marcha = ent.bits & 1, paro = ent.bits & 2;
  bool motor = sal & 1;
  pon(0, (marcha || motor) && !paro);  // S1: marcha con enclavamiento
  if (subidas & 8) sal ^= 8;           // S4: cambia con cada E4
}
static void tarea10ms() {
  static plc::Ton ton{TON_E3};
  static plc::Histeresis umbral{UMBRAL_ALTO, UMBRAL_BAJO};
  pon(1, ton.paso(ent.bits & 4));  // S2: E3 sostenida 2 s
  alarma = umbral.paso(ent.pot);
}
static void tarea100ms() {
  pon(2, alarma && !(sal & 4));  // S3 parpadea mientras hay alarma
}

// Paso 4: la imagen de salidas, a los pines, de una vez por ciclo.
static void escribeSalidas(uint8_t s) {
  for (int i = 0; i < 4; i++) digitalWrite(PIN_S[i], (s >> i) & 1);
}

static void esperaActiva(uint32_t us) {  // carga artificial
  int64_t fin = esp_timer_get_time() + us;
  while (esp_timer_get_time() < fin) {
  }
}

static void exploracion(void*) {
  esp_task_wdt_add(nullptr);  // el perro vigila a quien trabaja
  hw_timer_t* t = timerBegin(1000000);  // 1 MHz: 1 cuenta = 1 µs
  timerAttachInterrupt(t, tic);  // la ISR, en el núcleo de esta tarea
  timerAlarm(t, PERIODO_US, true, 0);
  uint32_t ciclo = 0;
  int64_t inicioAnterior = 0;
  for (;;) {
    uint32_t tics = ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    int64_t inicio = esp_timer_get_time();
    digitalWrite(PIN_DIAG, HIGH);
    filtra(leeEntradas());                    // pasos 1 y 2
    tarea1ms();                               // paso 3
    if (ciclo % 10 == 1) tarea10ms();         // desfasadas: nunca
    if (ciclo % 100 == 5) tarea100ms();       // en el mismo ciclo
    if (cargaExtraUs) esperaActiva(cargaExtraUs);
    escribeSalidas(parada ? 0 : sal);         // paso 4
    digitalWrite(PIN_DIAG, LOW);
    int64_t fin = esp_timer_get_time();
    // Desborde: el aviso siguiente llegó durante el ciclo. Se descarta
    // (borra la cuenta) para que el próximo ciclo espere a su aviso.
    uint32_t pendientes = ulTaskNotifyValueClear(nullptr, UINT32_MAX);
    if (fin - inicio > LIMITE_US) parada = true;
    if (ciclo > 0) {
      taskENTER_CRITICAL(&cerrojo);
      est.anota(inicio - inicioAnterior, fin - inicio, PERIODO_US,
                pendientes > 0, pendientes + tics - 1);
      taskEXIT_CRITICAL(&cerrojo);
    }
    inicioAnterior = inicio;
    esp_task_wdt_reset();
    ciclo++;
  }
}

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(20);
  for (uint8_t p : PIN_E) pinMode(p, INPUT_PULLUP);
  for (uint8_t p : PIN_S) pinMode(p, OUTPUT);
  pinMode(PIN_DIAG, OUTPUT);
  xTaskCreatePinnedToCore(exploracion, "exploracion", 4096, nullptr,
                          PRIO_EXPLORACION, &tareaExploracion,
                          ARDUINO_RUNNING_CORE);
}

// Órdenes por serie e informe de una línea por segundo.
void loop() {
  static uint32_t ultimo = 0;
  if (Serial.available()) {
    String orden = Serial.readStringUntil('\n');
    if (orden.startsWith("c")) {
      cargaExtraUs = orden.substring(1).toInt();
    }
    if (orden.startsWith("r")) parada = false;
  }
  if (millis() - ultimo < 1000) return;
  ultimo = millis();
  taskENTER_CRITICAL(&cerrojo);
  plc::EstadisticaCiclo e = est;  // copia corta y reinicio
  est = plc::EstadisticaCiclo{};
  taskEXIT_CRITICAL(&cerrojo);
  uint32_t media = e.ciclos ? e.sumaDuracion / e.ciclos : 0;
  // ent, sal y potBruto se leen sin cerrojo: solo son para mirar.
  Serial.printf("ciclo med %lu max %lu us  jitter %lu us  desb %lu"
                "  perd %lu  E=%X S=%X A=%u/%u%s\n",
                (unsigned long)media, (unsigned long)e.maxDuracion,
                (unsigned long)e.peorJitter,
                (unsigned long)e.desbordes,
                (unsigned long)e.ticsPerdidos, ent.bits, sal, potBruto,
                ent.pot, parada ? "  PARADA" : "");
}
