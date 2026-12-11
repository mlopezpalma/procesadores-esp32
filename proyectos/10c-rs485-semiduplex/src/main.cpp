// Capítulo 10c — RS-485 semidúplex entre dos placas.
// Cada placa lleva un transceptor de 3,3 V (MAX3485, SP3485...) con
// DE y /RE unidos al pin RTS de la UART1. En el modo
// UART_MODE_RS485_HALF_DUPLEX la propia UART sube RTS antes del
// primer bit y lo baja tras el último bit de parada: el programa no
// toca DE. El mismo programa vale para las dos placas: con el pin
// ROL a GND la placa es esclava; suelto (pull-up), maestra.
// El maestro pregunta cada 500 ms; el esclavo responde con su
// contador y su tiempo encendido. Tramas con CRC-16 como en 10b.
#include <Arduino.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_RX1 = 26, PIN_TX1 = 27;
constexpr int PIN_DE = 25, PIN_ROL = 23;  // DE/RE y rol
#elif CONFIG_IDF_TARGET_ESP32S2
constexpr int PIN_RX1 = 18, PIN_TX1 = 17;
constexpr int PIN_DE = 16, PIN_ROL = 21;  // DE/RE y rol
#elif CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_RX1 = 4, PIN_TX1 = 5;
constexpr int PIN_DE = 6, PIN_ROL = 7;  // DE/RE y rol
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_RX1 = 4, PIN_TX1 = 5;
constexpr int PIN_DE = 6, PIN_ROL = 7;  // DE/RE y rol
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_RX1 = 6, PIN_TX1 = 7;
constexpr int PIN_DE = 3, PIN_ROL = 2;  // DE/RE y rol
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_RX1 = 10, PIN_TX1 = 11;
constexpr int PIN_DE = 12, PIN_ROL = 22;  // DE/RE y rol
#endif

constexpr uint32_t BAUDIOS = 115200;
constexpr uint8_t INICIO = 0x7E;
constexpr uint32_t ESPERA_MS = 30;   // plazo de respuesta
bool esclavo = false;

uint16_t crc16(const uint8_t *p, size_t n, uint16_t crc = 0xFFFF) {
  while (n--) {
    crc ^= uint16_t(*p++) << 8;
    for (int k = 0; k < 8; k++)
      crc = (crc & 0x8000) ? (crc << 1) ^ 0x1021 : crc << 1;
  }
  return crc;
}

void enviar(const char *txt) {
  uint8_t t[40];
  const uint8_t n = strnlen(txt, 32);
  t[0] = INICIO;
  t[1] = n;
  memcpy(t + 2, txt, n);
  const uint16_t c = crc16(t + 1, n + 1);
  t[n + 2] = c >> 8;
  t[n + 3] = c & 0xFF;
  Serial1.write(t, n + 4);
  Serial1.flush();                   // espera al último bit
}

// Lee una trama completa; devuelve su longitud o -1 si no llega
// a tiempo o el CRC no cuadra.
int recibir(char *txt, uint32_t plazoMs) {
  uint8_t buf[36];
  int pos = -1;
  const uint32_t t0 = millis();
  while (millis() - t0 < plazoMs) {
    if (!Serial1.available()) { delay(1); continue; }
    const uint8_t b = Serial1.read();
    if (pos < 0) { pos = (b == INICIO) ? 0 : -1; continue; }
    buf[pos++] = b;
    if (buf[0] > 32) return -1;
    if (pos < buf[0] + 3) continue;
    const uint16_t c = (buf[buf[0] + 1] << 8) | buf[buf[0] + 2];
    if (crc16(buf, buf[0] + 1) != c) return -1;
    memcpy(txt, buf + 1, buf[0]);
    txt[buf[0]] = '\0';
    return buf[0];
  }
  return -1;
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  pinMode(PIN_ROL, INPUT_PULLUP);
  esclavo = digitalRead(PIN_ROL) == LOW;
  Serial1.begin(BAUDIOS, SERIAL_8N1, PIN_RX1, PIN_TX1);
  Serial1.setPins(-1, -1, -1, PIN_DE);   // RTS = DE y /RE
  if (!Serial1.setMode(UART_MODE_RS485_HALF_DUPLEX))
    Serial.println("¡No se pudo activar el modo RS-485!");
  Serial.println(esclavo ? "Placa ESCLAVA" : "Placa MAESTRA");
}

void loop() {
  static uint32_t preguntas = 0, respuestas = 0, fallos = 0;
  char txt[33];
  if (esclavo) {
    if (recibir(txt, 1000) > 0 && txt[0] == '?') {
      char r[33];
      snprintf(r, sizeof r, "n=%lu t=%lus",
               (unsigned long)++respuestas,
               (unsigned long)(millis() / 1000));
      enviar(r);
      Serial.printf("pregunta «%s» -> «%s»\n", txt, r);
    }
    return;
  }
  snprintf(txt, sizeof txt, "?%lu", (unsigned long)++preguntas);
  const uint32_t t0 = micros();
  enviar(txt);
  if (recibir(txt, ESPERA_MS) > 0) {
    Serial.printf("respuesta «%s» en %lu µs\n", txt,
                  (unsigned long)(micros() - t0));
  } else {
    Serial.printf("sin respuesta (%lu fallos)\n",
                  (unsigned long)++fallos);
  }
  delay(500);
}
