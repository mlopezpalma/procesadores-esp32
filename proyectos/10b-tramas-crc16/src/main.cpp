// Capítulo 10b — Protocolo con tramas, CRC-16 y reintentos.
// Trama: 0x7E | longitud | secuencia | datos | CRC alto | CRC bajo.
// El CRC-16/CCITT-FALSE (polinomio 0x1021, inicio 0xFFFF) cubre
// longitud, secuencia y datos. UART1 va en bucle (puente TX -> RX):
// el emisor estropea a propósito una trama de cada cinco y el
// receptor, que corre en el callback onReceive, la descarta. Si la
// trama no se confirma en 20 ms, el emisor la repite.
#include <Arduino.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_RX1 = 26, PIN_TX1 = 27;
#elif CONFIG_IDF_TARGET_ESP32S2
constexpr int PIN_RX1 = 18, PIN_TX1 = 17;
#elif CONFIG_IDF_TARGET_ESP32S3 || CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_RX1 = 4, PIN_TX1 = 5;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_RX1 = 6, PIN_TX1 = 7;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_RX1 = 10, PIN_TX1 = 11;
#endif

constexpr uint8_t INICIO = 0x7E;     // delimitador de trama
constexpr uint8_t MAX_DATOS = 32;
constexpr uint32_t ESPERA_MS = 20;   // tiempo para confirmar
constexpr int MAX_INTENTOS = 3;

uint16_t crc16(const uint8_t *p, size_t n, uint16_t crc = 0xFFFF) {
  while (n--) {
    crc ^= uint16_t(*p++) << 8;
    for (int k = 0; k < 8; k++)
      crc = (crc & 0x8000) ? (crc << 1) ^ 0x1021 : crc << 1;
  }
  return crc;
}

// ---- receptor: máquina de estados alimentada byte a byte
volatile int16_t ultimaBuena = -1;   // secuencia aceptada
volatile uint32_t descartadas = 0;   // tramas con CRC malo

void recibirByte(uint8_t b) {
  static uint8_t buf[MAX_DATOS + 4];
  static int pos = -1;               // -1: esperando INICIO
  if (pos < 0) {
    if (b == INICIO) pos = 0;
    return;
  }
  buf[pos++] = b;
  const int largo = buf[0];
  if (largo > MAX_DATOS) { pos = -1; return; }   // longitud absurda
  if (pos < largo + 4) return;       // faltan bytes
  // buf = largo | secuencia | datos | crc alto | crc bajo
  const uint16_t llegado = (buf[largo + 2] << 8) | buf[largo + 3];
  if (crc16(buf, largo + 2) == llegado) ultimaBuena = buf[1];
  else descartadas++;
  pos = -1;
}

void alRecibir() {                   // lo llama la tarea de la UART
  while (Serial1.available()) recibirByte(Serial1.read());
}

// ---- emisor
void enviarTrama(uint8_t sec, const char *txt, bool estropear) {
  uint8_t t[MAX_DATOS + 5];
  const uint8_t n = strnlen(txt, MAX_DATOS);
  t[0] = INICIO;
  t[1] = n;
  t[2] = sec;
  memcpy(t + 3, txt, n);
  const uint16_t c = crc16(t + 1, n + 2);
  t[n + 3] = c >> 8;
  t[n + 4] = c & 0xFF;
  if (estropear) t[3] ^= 0x04;       // un bit cambiado por «ruido»
  Serial1.write(t, n + 5);
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Serial1.begin(115200, SERIAL_8N1, PIN_RX1, PIN_TX1);
  Serial1.setRxTimeout(2);           // 2 símbolos de silencio
  Serial1.onReceive(alRecibir);
  Serial.printf("CRC de \"123456789\": 0x%04X (debe ser 0x29B1)\n",
                crc16((const uint8_t *)"123456789", 9));
}

void loop() {
  static uint8_t sec = 0;
  static uint32_t enviadas = 0, reintentos = 0, perdidas = 0;
  char txt[MAX_DATOS + 1];
  snprintf(txt, sizeof txt, "medida %u", (unsigned)sec);

  bool ok = false;
  for (int i = 0; i < MAX_INTENTOS && !ok; i++) {
    if (i > 0) reintentos++;
    const bool ruido = (i == 0) && (sec % 5 == 0);
    enviarTrama(sec, txt, ruido);
    enviadas++;
    const uint32_t t0 = millis();
    while (millis() - t0 < ESPERA_MS && !ok) {
      ok = (ultimaBuena == sec);
      delay(1);
    }
  }
  if (!ok) perdidas++;
  Serial.printf("sec %3u %s  enviadas %lu  reintentos %lu  "
                "CRC malos %lu  perdidas %lu\n", (unsigned)sec,
                ok ? "OK " : "NO ", (unsigned long)enviadas,
                (unsigned long)reintentos,
                (unsigned long)descartadas,
                (unsigned long)perdidas);
  sec++;
  delay(500);
}
