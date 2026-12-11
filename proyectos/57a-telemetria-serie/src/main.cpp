// Capítulo 57a — Telemetría y órdenes por el puerto serie con tramas.
// Trama del capítulo 10 (proyecto 10b): 0x7E | largo | secuencia |
// datos | CRC alto | CRC bajo, con CRC-16/CCITT-FALSE sobre largo,
// secuencia y datos. El primer byte de los datos dice el tipo:
//   0x01 MEDIDA    placa -> PC: t_ms u32, temp i16 (0,01 °C), led u8
//   0x02 ORDEN     PC -> placa: código u8, valor i32
//   0x03 RESPUESTA placa -> PC: código u8, error u8, valor i32
// Todo en little-endian. La respuesta lleva la secuencia de la orden.
// Al otro lado: repo/python/esp32pc (tramas.py y serie.py).
#include <Arduino.h>

constexpr uint8_t INICIO = 0x7E;
constexpr uint8_t MAX_DATOS = 32;
constexpr uint8_t T_MEDIDA = 0x01, T_ORDEN = 0x02, T_RESP = 0x03;
constexpr uint8_t O_LED = 1, O_PERIODO = 2;    // códigos de orden

uint32_t periodoMs = 1000;        // cada cuánto se envía una medida
bool led = false;

uint16_t crc16(const uint8_t *p, size_t n, uint16_t crc = 0xFFFF) {
  while (n--) {
    crc ^= uint16_t(*p++) << 8;
    for (int k = 0; k < 8; k++)
      crc = (crc & 0x8000) ? (crc << 1) ^ 0x1021 : crc << 1;
  }
  return crc;
}

void enviarTrama(uint8_t sec, const uint8_t *datos, uint8_t n) {
  uint8_t t[MAX_DATOS + 5];
  t[0] = INICIO;
  t[1] = n;
  t[2] = sec;
  memcpy(t + 3, datos, n);
  uint16_t c = crc16(t + 1, n + 2);
  t[n + 3] = c >> 8;
  t[n + 4] = c & 0xFF;
  Serial.write(t, n + 5);
}

void ponerLed(bool encendido) {
  led = encendido;
#ifdef RGB_BUILTIN
  rgbLedWrite(RGB_BUILTIN, 0, 0, led ? 40 : 0);   // azul
#endif
}

// Ejecuta una orden y contesta con la misma secuencia.
void atender(uint8_t sec, const uint8_t *d, uint8_t n) {
  uint8_t r[7] = {T_RESP, 0, 0};
  int32_t valor = 0;
  if (n == 6 && d[0] == T_ORDEN) {
    r[1] = d[1];
    memcpy(&valor, d + 2, 4);     // el ESP32 también es little-endian
    if (d[1] == O_LED) ponerLed(valor != 0);
    else if (d[1] == O_PERIODO && valor >= 50 && valor <= 60000)
      periodoMs = valor;
    else r[2] = 1;                // código o valor no válidos
  } else {
    r[2] = 2;                     // no es una orden bien formada
  }
  memcpy(r + 3, &valor, 4);
  enviarTrama(sec, r, sizeof r);
}

// Receptor byte a byte, la máquina de estados del 10b.
void recibirByte(uint8_t b) {
  static uint8_t buf[MAX_DATOS + 4];
  static int pos = -1;            // -1: esperando INICIO
  if (pos < 0) {
    if (b == INICIO) pos = 0;
    return;
  }
  buf[pos++] = b;
  const int largo = buf[0];
  if (largo > MAX_DATOS) { pos = -1; return; }
  if (pos < largo + 4) return;
  const uint16_t llegado = (buf[largo + 2] << 8) | buf[largo + 3];
  if (crc16(buf, largo + 2) == llegado) atender(buf[1], buf + 2, largo);
  pos = -1;                       // con CRC malo, se descarta
}

void setup() {
  Serial.begin(115200);
  ponerLed(false);
}

void loop() {
  static uint32_t t = 0;
  static uint8_t sec = 0;
  while (Serial.available()) recibirByte(Serial.read());
  if (millis() - t >= periodoMs) {
    t = millis();
    uint8_t m[8] = {T_MEDIDA};
    uint32_t ahora = millis();
    int16_t temp = (int16_t)lroundf(temperatureRead() * 100);
    memcpy(m + 1, &ahora, 4);
    memcpy(m + 5, &temp, 2);
    m[7] = led;
    enviarTrama(sec++, m, sizeof m);
  }
}
