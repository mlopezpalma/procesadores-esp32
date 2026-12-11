// Capítulo 4 — Antirrebote de un pulsador.
// El pulsador va de PIN_PULSADOR a GND con la resistencia de pull-up
// interna. Se cuentan a la vez tres cosas:
//  1) flancos brutos: todos los flancos de bajada que ve la ISR;
//  2) pulsaciones con bloqueo: la ISR ignora flancos durante 20 ms;
//  3) pulsaciones por muestreo: el bucle mira el pin cada 1 ms y solo
//     acepta un cambio cuando lleva ESTABLE_MS milisegundos igual.
// Con un filtro RC bien calculado, los tres contadores coinciden.
#include <Arduino.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr uint8_t PIN_PULSADOR = 23;  // a GND a través del pulsador
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr uint8_t PIN_PULSADOR = 21;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr uint8_t PIN_PULSADOR = 22;
#else  // ESP32-S2, ESP32-S3 y ESP32-C3
constexpr uint8_t PIN_PULSADOR = 7;
#endif

constexpr uint32_t BLOQUEO_US = 20000;  // ventana de la ISR: 20 ms
constexpr uint32_t ESTABLE_MS = 10;     // muestreo: 10 lecturas iguales

volatile uint32_t flancosBrutos = 0;
volatile uint32_t pulsacionesIsr = 0;
volatile int64_t ultimoAceptado = -1000000;  // en microsegundos

void ARDUINO_ISR_ATTR alBajar() {
  flancosBrutos++;
  const int64_t ahora = esp_timer_get_time();
  if (ahora - ultimoAceptado >= BLOQUEO_US) {
    ultimoAceptado = ahora;
    pulsacionesIsr++;
  }
}

// Antirrebote por muestreo: una máquina de estados muy pequeña.
bool estadoEstable = HIGH;     // HIGH = suelto (pull-up)
bool ultimaLectura = HIGH;
uint32_t lecturasIguales = 0;
uint32_t pulsacionesMuestreo = 0;

void muestrear() {
  const bool lectura = digitalRead(PIN_PULSADOR);
  if (lectura == ultimaLectura) {
    lecturasIguales++;
  } else {
    lecturasIguales = 0;
  }
  ultimaLectura = lectura;
  if (lecturasIguales >= ESTABLE_MS && lectura != estadoEstable) {
    estadoEstable = lectura;
    if (estadoEstable == LOW) pulsacionesMuestreo++;  // se ha pulsado
  }
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  pinMode(PIN_PULSADOR, INPUT_PULLUP);
  attachInterrupt(PIN_PULSADOR, alBajar, FALLING);
  Serial.printf("Pulsador en GPIO%d. Pulsa varias veces.\n",
                PIN_PULSADOR);
}

void loop() {
  static uint32_t ultimaMuestra = 0;
  static uint32_t ultimoInforme = 0;
  static uint32_t brutosAntes = 0;
  if (millis() - ultimaMuestra >= 1) {   // 1 kHz de muestreo
    ultimaMuestra = millis();
    muestrear();
  }
  const bool hayNovedad = flancosBrutos != brutosAntes;
  if (millis() - ultimoInforme >= 1000 && hayNovedad) {
    ultimoInforme = millis();
    brutosAntes = flancosBrutos;
    Serial.printf("brutos %lu | bloqueo ISR %lu | muestreo %lu\n",
                  flancosBrutos, pulsacionesIsr, pulsacionesMuestreo);
  }
}
