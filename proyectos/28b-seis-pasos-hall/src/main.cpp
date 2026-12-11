// Capítulo 28b — Conmutación en seis pasos con sensores Hall.
// Puente trifásico con entradas IN y EN por fase (DRV8313 o similar):
// EN = 0 deja la fase flotando; con EN = 1, IN con PWM la sube y
// IN = 0 la baja. Los tres Hall dan un código de 1 a 6 que dice en
// qué sector de 60° eléctricos está el rotor; la tabla elige qué
// fase sube y cuál baja para que el campo vaya 60°–120° por delante
// del imán. El bucle lee los Hall sin parar y conmuta al cambiar.
// Órdenes: d 20 (ciclo del PWM, %), r (invierte el giro)
#include <Arduino.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int IN[3] = {25, 26, 27}, EN[3] = {32, 33, 13};
constexpr int HALL[3] = {34, 35, 36};   // pull-up externa de 10 k
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int IN[3] = {4, 5, 6}, EN[3] = {7, 15, 16};
constexpr int HALL[3] = {10, 11, 12};
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int IN[3] = {18, 19, 20}, EN[3] = {21, 22, 23};
constexpr int HALL[3] = {2, 3, 6};
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int IN[3] = {10, 11, 12}, EN[3] = {13, 14, 22};
constexpr int HALL[3] = {1, 2, 3};
#endif

constexpr uint32_t F_PWM = 20000;       // por encima del oído
constexpr uint8_t BITS = 10;
constexpr float CICLO_MAX = 50;         // % (motor pequeño, banco)
constexpr int PARES_POLOS = 7;          // de tu motor

// Código Hall -> {fase alta, fase baja} (0=A, 1=B, 2=C).
// La misma tabla sale de control/bldc.py (TABLA_SEIS_PASOS).
constexpr int8_t TABLA[8][2] = {
  {-1, -1},  // 0: imposible -> todo apagado
  {1, 2},    // 1: B alta, C baja
  {0, 1},    // 2: A alta, B baja
  {0, 2},    // 3
  {2, 0},    // 4
  {1, 0},    // 5
  {2, 1},    // 6
  {-1, -1},  // 7: imposible (sensor suelto o sin alimentar)
};

float ciclo = 0;
bool inverso = false;

int leerHall() {
  return digitalRead(HALL[0]) << 2 | digitalRead(HALL[1]) << 1 |
         digitalRead(HALL[2]);
}

void conmutar(int codigo) {
  int alta = TABLA[codigo][0], baja = TABLA[codigo][1];
  if (inverso) std::swap(alta, baja);   // campo hacia el otro lado
  const uint32_t d = lround(ciclo / 100 * ((1 << BITS) - 1));
  for (int f = 0; f < 3; f++) {
    const bool activa = (f == alta || f == baja) && alta >= 0;
    ledcWrite(IN[f], f == alta ? d : 0);
    digitalWrite(EN[f], activa);        // la tercera fase flota
  }
}

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(20);
  delay(1500);
  for (int f = 0; f < 3; f++) {
    pinMode(EN[f], OUTPUT);
    digitalWrite(EN[f], LOW);           // arranca flotando
    ledcAttach(IN[f], F_PWM, BITS);
    ledcWrite(IN[f], 0);
    pinMode(HALL[f], INPUT_PULLUP);     // Hall de colector abierto
  }
  Serial.println("28b: d %, r");
}

void loop() {
  static int anterior = -1;
  static uint32_t flancos = 0, tInforme = millis();
  const int codigo = leerHall();
  if (codigo != anterior) {             // nuevo sector: conmutar
    conmutar(codigo);
    if (anterior >= 0) flancos++;
    anterior = codigo;
  }
  if (millis() - tInforme >= 500) {
    // 6 flancos por vuelta eléctrica; PARES_POLOS vueltas eléctricas
    // por vuelta mecánica
    const float rpm = flancos / 0.5f * 60 / (6.0f * PARES_POLOS);
    Serial.printf("hall=%d%d%d  ciclo=%.0f %%  %.0f rpm\n",
                  codigo >> 2, codigo >> 1 & 1, codigo & 1, ciclo, rpm);
    flancos = 0;
    tInforme = millis();
  }
  if (!Serial.available()) return;
  String l = Serial.readStringUntil('\n');
  l.trim();
  if (l.startsWith("d"))
    ciclo = constrain(l.substring(2).toFloat(), 0.0f, CICLO_MAX);
  else if (l.startsWith("r"))
    inverso = !inverso;
  conmutar(codigo);                     // aplica el cambio ya
}
