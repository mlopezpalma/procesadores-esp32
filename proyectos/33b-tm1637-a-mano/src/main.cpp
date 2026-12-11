// Capítulo 33 — Cuatro dígitos de siete segmentos con un TM1637,
// con el protocolo escrito a mano (sin biblioteca): START, bytes
// LSB primero con ACK, STOP. Muestra un cronómetro MM:SS con los
// dos puntos parpadeando y cambia el brillo cada 10 s.
#include <Arduino.h>

// Pines por variante: CLK y DIO, fuera de los de arranque
#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_CLK = 25, PIN_DIO = 26;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_CLK = 4, PIN_DIO = 5;
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_CLK = 4, PIN_DIO = 5;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_CLK = 18, PIN_DIO = 19;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_CLK = 10, PIN_DIO = 11;
#endif

constexpr uint32_t MEDIO_US = 5;   // medio periodo: CLK a 100 kHz
// Segmentos de 0 a 9: bit 0 = a ... bit 6 = g, bit 7 = punto/dos puntos
constexpr uint8_t CIFRA[10] = {0x3F, 0x06, 0x5B, 0x4F, 0x66,
                               0x6D, 0x7D, 0x07, 0x7F, 0x6F};

// Drenador abierto: 0 tira la línea a masa, 1 la suelta (pull-up)
inline void clk(int v) { digitalWrite(PIN_CLK, v); }
inline void dio(int v) { digitalWrite(PIN_DIO, v); }
inline void espera() { delayMicroseconds(MEDIO_US); }

void start() {            // DIO baja con CLK a 1
  dio(1); clk(1); espera();
  dio(0); espera();
  clk(0);
}

void stop() {             // DIO sube con CLK a 1
  clk(0); dio(0); espera();
  clk(1); espera();
  dio(1); espera();
}

// Envía un byte, LSB primero; devuelve true si el TM1637 da ACK
bool escribir(uint8_t b) {
  for (int k = 0; k < 8; k++) {
    clk(0);
    dio((b >> k) & 1);    // DIO cambia con CLK a 0
    espera();
    clk(1);               // el TM1637 lee en la subida
    espera();
  }
  clk(0);
  dio(1);                 // se suelta DIO: el TM1637 la tira a 0
  espera();
  clk(1);
  const bool ack = digitalRead(PIN_DIO) == 0;
  espera();
  clk(0);
  return ack;
}

// Tres tramas: orden de datos, dirección + 4 dígitos, control
bool mostrar(const uint8_t seg[4], uint8_t brillo) {
  bool ok = true;
  start(); ok &= escribir(0x40); stop();     // dirección automática
  start(); ok &= escribir(0xC0);             // desde el dígito 0
  for (int i = 0; i < 4; i++) ok &= escribir(seg[i]);
  stop();
  start(); ok &= escribir(0x88 | (brillo & 7)); stop();  // encendida
  return ok;
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_CLK, OUTPUT_OPEN_DRAIN);
  pinMode(PIN_DIO, OUTPUT_OPEN_DRAIN);
  clk(1); dio(1);
}

void loop() {
  static uint32_t ultimo = 0;
  if (millis() - ultimo < 500) return;      // cada medio segundo
  ultimo = millis();
  const uint32_t s = millis() / 1000;
  const bool puntos = (millis() / 500) % 2; // parpadeo a 1 Hz
  uint8_t seg[4] = {CIFRA[(s / 600) % 10], CIFRA[(s / 60) % 10],
                    CIFRA[(s % 60) / 10], CIFRA[s % 10]};
  if (puntos) seg[1] |= 0x80;               // los dos puntos
  const uint8_t brillo = (s / 10) % 8;
  const uint32_t t0 = micros();
  const bool ok = mostrar(seg, brillo);
  const uint32_t dt = micros() - t0;
  Serial.printf("%02lu:%02lu brillo %u %s, %lu us\n", s / 60 % 100,
                s % 60, brillo, ok ? "ACK" : "SIN ACK", dt);
}
