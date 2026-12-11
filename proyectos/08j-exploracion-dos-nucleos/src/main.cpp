// Capítulo 8, caso 10 — Exploración de E/S en un núcleo y
// comunicaciones en el otro (08j). La tarea de exploración de 07d va
// fijada al núcleo 1; la WiFi, el servidor web y el puerto serie, al 0.
// La imagen de E/S se publica con una copia corta bajo portMUX, y las
// órdenes que llegan por la red esperan en un buzón hasta el principio
// del ciclo siguiente. Al arrancar mide el jitter del ciclo en tres
// escenarios; después se queda en el reparto bueno y atiende órdenes.
#include <Arduino.h>
#include <WebServer.h>
#include <esp_task_wdt.h>
#include <esp_timer.h>
#include "carga_red.h"
#include "logica.h"

static_assert(portNUM_PROCESSORS == 2, "08j: solo ESP32 y ESP32-S3");

constexpr uint32_t PERIODO_US = 1000;         // ciclo de 1 ms
constexpr UBaseType_t PRIO_EXPLORACION = 10;  // > comunicaciones (3)
constexpr uint32_t CICLOS_ESCENARIO = 5000;   // 5 s por escenario

// Lo que comparten los dos núcleos, siempre bajo el cerrojo.
struct Publicada {  // copia de la imagen del último ciclo
  uint8_t entradas, salidas;
  uint16_t pot;
};
static portMUX_TYPE cerrojo = portMUX_INITIALIZER_UNLOCKED;
static Publicada publicada;
static uint8_t buzon;  // órdenes: bit 0 marcha, 1 paro, 3 cambia S4
static plc::EstadisticaCiclo est;

static void ordena(uint8_t bits) {  // la llaman la web y el serie
  taskENTER_CRITICAL(&cerrojo);
  buzon |= bits;
  taskEXIT_CRITICAL(&cerrojo);
}

static TaskHandle_t tareaExploracion = nullptr;
static SemaphoreHandle_t terminado;

static void ARDUINO_ISR_ATTR tic() {
  BaseType_t despertar = pdFALSE;
  vTaskNotifyGiveFromISR(tareaExploracion, &despertar);
  portYIELD_FROM_ISR(despertar);
}

// La exploración de 07d; ciclos = 0 la deja correr para siempre.
static void exploracion(void* param) {
  uint32_t ciclos = (uint32_t)(uintptr_t)param;
  esp_task_wdt_add(nullptr);
  hw_timer_t* t = timerBegin(1000000);  // la ISR, en este núcleo
  timerAttachInterrupt(t, tic);
  timerAlarm(t, PERIODO_US, true, 0);
  int64_t inicioAnterior = 0;
  for (uint32_t ciclo = 0; ciclos == 0 || ciclo < ciclos; ciclo++) {
    uint32_t tics = ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    int64_t inicio = esp_timer_get_time();
    digitalWrite(PIN_DIAG, HIGH);
    uint8_t bruto = leeEntradas();
    taskENTER_CRITICAL(&cerrojo);  // recoge las órdenes de la red
    uint8_t orden = buzon;
    buzon = 0;
    taskEXIT_CRITICAL(&cerrojo);
    filtra(bruto);
    ent.bits |= orden & 0b0011;  // marcha y paro, como un pulsador
    subidas |= orden & 0b1000;   // S4, como un flanco de E4
    tarea1ms();
    if (ciclo % 10 == 1) tarea10ms();
    if (ciclo % 100 == 5) tarea100ms();
    escribeSalidas(sal);
    digitalWrite(PIN_DIAG, LOW);
    int64_t fin = esp_timer_get_time();
    uint32_t pendientes = ulTaskNotifyValueClear(nullptr, UINT32_MAX);
    taskENTER_CRITICAL(&cerrojo);  // publica: copia de 4 bytes
    publicada = {ent.bits, sal, ent.pot};
    if (ciclo > 0) {
      est.anota(inicio - inicioAnterior, fin - inicio, PERIODO_US,
                pendientes > 0, pendientes + tics - 1);
    }
    taskEXIT_CRITICAL(&cerrojo);
    inicioAnterior = inicio;
    esp_task_wdt_reset();
  }
  timerEnd(t);
  esp_task_wdt_delete(nullptr);
  xSemaphoreGive(terminado);
  vTaskDelete(nullptr);
}

static plc::EstadisticaCiclo recogeEstadistica() {
  taskENTER_CRITICAL(&cerrojo);
  plc::EstadisticaCiclo e = est;
  est = plc::EstadisticaCiclo{};
  taskEXIT_CRITICAL(&cerrojo);
  return e;
}

static void imprime(const char* nombre,
                    const plc::EstadisticaCiclo& e) {
  uint32_t media = e.ciclos ? e.sumaDuracion / e.ciclos : 0;
  Serial.printf("%-18s %6lu %6lu %7lu %6lu %6lu\n", nombre,
                (unsigned long)media, (unsigned long)e.maxDuracion,
                (unsigned long)e.peorJitter, (unsigned long)e.desbordes,
                (unsigned long)e.ticsPerdidos);
}

// Un escenario de medida: la exploración en un núcleo, 5 s.
static void escenario(const char* nombre, BaseType_t nucleo,
                      bool conRed) {
  carga::activa = conRed;
  delay(500);
  recogeEstadistica();
  xTaskCreatePinnedToCore(exploracion, "exploracion", 4096,
                          (void*)(uintptr_t)CICLOS_ESCENARIO,
                          PRIO_EXPLORACION, &tareaExploracion, nucleo);
  xSemaphoreTake(terminado, portMAX_DELAY);
  carga::activa = false;
  imprime(nombre, recogeEstadistica());
}

static WebServer servidor(80);

static void responde(uint8_t orden) {
  ordena(orden);
  servidor.send(200, "text/plain", "orden en el buzón\n");
}

static void webEstado() {
  taskENTER_CRITICAL(&cerrojo);
  Publicada p = publicada;  // copia corta; se formatea fuera
  taskEXIT_CRITICAL(&cerrojo);
  char texto[48];
  snprintf(texto, sizeof texto, "E=%X S=%X A=%u\n", p.entradas,
           p.salidas, p.pot);
  servidor.send(200, "text/plain", texto);
}

// Comunicaciones, fijadas al núcleo 0 junto a la WiFi.
static void comunicaciones(void*) {
  bool web = WiFi.status() == WL_CONNECTED;
  if (web) {
    servidor.on("/", webEstado);
    servidor.on("/marcha", [] { responde(0b0001); });
    servidor.on("/paro", [] { responde(0b0010); });
    servidor.on("/s4", [] { responde(0b1000); });
    servidor.begin();
    Serial.printf("Web: http://%s/\n",
                  WiFi.localIP().toString().c_str());
  }
  uint32_t ultimo = millis();
  for (;;) {
    if (web) servidor.handleClient();
    int c = Serial.read();  // órdenes por serie: m, p y 4
    if (c == 'm') ordena(0b0001);
    if (c == 'p') ordena(0b0010);
    if (c == '4') ordena(0b1000);
    if (millis() - ultimo >= 1000) {
      ultimo = millis();
      imprime("núcleo 1, servicio", recogeEstadistica());
    }
    vTaskDelay(pdMS_TO_TICKS(2));
  }
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  iniciaPines();
  terminado = xSemaphoreCreateBinary();
  carga::iniciar();
  Serial.printf("\n%s, %d núcleos. Red: %s\n", ESP.getChipModel(),
                portNUM_PROCESSORS,
                WiFi.status() == WL_CONNECTED ? "UDP" : "escaneos");
  Serial.println("Escenario           media    máx.  jitter  desb."
                 "  perd.");
  escenario("sin red, núcleo 1", 1, false);
  escenario("red, núcleo 0", 0, true);
  escenario("red, núcleo 1", 1, true);
  // Servicio: exploración sin fin en el 1, comunicaciones en el 0.
  xTaskCreatePinnedToCore(exploracion, "exploracion", 4096, nullptr,
                          PRIO_EXPLORACION, &tareaExploracion, 1);
  xTaskCreatePinnedToCore(comunicaciones, "comunicaciones", 6144,
                          nullptr, 3, nullptr, 0);
  vTaskDelete(nullptr);  // loop() no hace falta
}

void loop() {}
