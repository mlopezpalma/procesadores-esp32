// Capítulo 33, ejercicio 7 — mostrarNumero(n) en un TM1637:
// de -999 a 9999, sin ceros a la izquierda, con el segmento g como
// signo menos y "----" fuera de rango. El protocolo es el de 33b.
#include <Arduino.h>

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

constexpr uint32_t MEDIO_US = 5;
constexpr uint8_t CIFRA[10] = {0x3F, 0x06, 0x5B, 0x4F, 0x66,
                               0x6D, 0x7D, 0x07, 0x7F, 0x6F};
constexpr uint8_t MENOS = 0x40;    // solo el segmento g
constexpr uint8_t NADA = 0x00;

inline void clk(int v) { digitalWrite(PIN_CLK, v); }
inline void dio(int v) { digitalWrite(PIN_DIO, v); }
inline void espera() { delayMicroseconds(MEDIO_US); }
void start() { dio(1); clk(1); espera(); dio(0); espera(); clk(0); }
void stop() { clk(0); dio(0); espera(); clk(1); espera(); dio(1); }

bool escribir(uint8_t b) {
  for (int k = 0; k < 8; k++) {        // LSB primero
    clk(0); dio((b >> k) & 1); espera(); clk(1); espera();
  }
  clk(0); dio(1); espera(); clk(1);
  const bool ack = digitalRead(PIN_DIO) == 0;
  espera(); clk(0);
  return ack;
}

bool enviar(const uint8_t seg[4]) {
  bool ok = true;
  start(); ok &= escribir(0x40); stop();
  start(); ok &= escribir(0xC0);
  for (int i = 0; i < 4; i++) ok &= escribir(seg[i]);
  stop();
  start(); ok &= escribir(0x8C); stop();   // encendida, brillo 4
  return ok;
}

// Rellena los 4 dígitos de derecha a izquierda
bool mostrarNumero(int n) {
  uint8_t seg[4] = {MENOS, MENOS, MENOS, MENOS};   // "----"
  if (n >= -999 && n <= 9999) {
    const bool negativo = n < 0;
    int resto = negativo ? -n : n;
    int i = 3;
    do {                                // al menos una cifra (el 0)
      seg[i--] = CIFRA[resto % 10];
      resto /= 10;
    } while (resto > 0 && i >= 0);
    if (negativo) seg[i--] = MENOS;     // el signo, pegado al número
    while (i >= 0) seg[i--] = NADA;     // sin ceros a la izquierda
  }
  return enviar(seg);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_CLK, OUTPUT_OPEN_DRAIN);
  pinMode(PIN_DIO, OUTPUT_OPEN_DRAIN);
  clk(1); dio(1);
}

void loop() {
  const int pruebas[] = {0, 7, -42, 1234, 10000, -999, 9999};
  for (int n : pruebas) {
    const bool ok = mostrarNumero(n);
    Serial.printf("%6d -> %s\n", n, ok ? "ACK" : "SIN ACK");
    delay(1500);
  }
}
