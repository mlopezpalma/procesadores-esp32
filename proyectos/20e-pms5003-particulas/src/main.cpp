// Capítulo 20, proyecto e — PMS5003: partículas por UART, sin
// biblioteca. El sensor envía en modo activo una trama de 32 bytes:
// 0x42 0x4D, longitud (28), 13 palabras de 16 bits big endian y una
// suma de control de 16 bits. El programa sincroniza con la
// cabecera, comprueba la suma y muestra PM1,0, PM2,5 y PM10.
// Órdenes: 's' duerme el sensor (para el ventilador), 'w' lo
// despierta; las lecturas de los primeros 30 s se descartan.
#include <Arduino.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_RX = 26, PIN_TX = 27;   // RX <- TX del PMS5003
#elif CONFIG_IDF_TARGET_ESP32S3 || CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_RX = 4, PIN_TX = 5;
#elif CONFIG_IDF_TARGET_ESP32S2
constexpr int PIN_RX = 18, PIN_TX = 17;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_RX = 6, PIN_TX = 7;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_RX = 10, PIN_TX = 11;
#endif
constexpr uint32_t BAUDIOS = 9600;        // fijo en el PMS5003
constexpr uint32_t CALENTAR_MS = 30000;   // tras despertar

uint8_t trama[32];
uint8_t n = 0;                 // bytes recibidos de la trama actual
uint32_t tDespertar = 0;
uint32_t buenas = 0, malas = 0;

uint16_t palabra(uint8_t i) {  // palabra i (0..12), big endian
  return (trama[4 + 2 * i] << 8) | trama[5 + 2 * i];
}

void orden(uint8_t cmd, uint8_t dato) {  // 0x42 0x4D cmd 0 dato suma
  uint8_t o[7] = {0x42, 0x4D, cmd, 0x00, dato, 0, 0};
  uint16_t suma = 0;
  for (int i = 0; i < 5; i++) suma += o[i];
  o[5] = suma >> 8;
  o[6] = suma & 0xFF;
  Serial1.write(o, sizeof o);
}

void procesarTrama() {
  uint16_t suma = 0;
  for (int i = 0; i < 30; i++) suma += trama[i];
  uint16_t recibida = (trama[30] << 8) | trama[31];
  if (suma != recibida) {
    malas++;
    Serial.printf("# suma mala: %04X != %04X\n", suma, recibida);
    return;
  }
  buenas++;
  if (millis() - tDespertar < CALENTAR_MS) return;  // ventilador
  // palabras 3-5: µg/m³ «atmosféricas»; 6-11: partículas en 0,1 L
  Serial.printf("%lu,%u,%u,%u,%u,%u,%lu\n",
                (unsigned long)(millis() / 1000), palabra(3),
                palabra(4), palabra(5), palabra(6), palabra(9),
                (unsigned long)malas);
}

void recibir(uint8_t b) {
  // Máquina de estados: 0x42, 0x4D y después 30 bytes más
  if (n == 0 && b != 0x42) return;
  if (n == 1 && b != 0x4D) { n = 0; return; }
  trama[n++] = b;
  if (n == 4 && ((trama[2] << 8) | trama[3]) != 28) { n = 0; return; }
  if (n == 32) {
    procesarTrama();
    n = 0;
  }
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Serial1.begin(BAUDIOS, SERIAL_8N1, PIN_RX, PIN_TX);
  tDespertar = millis();
  Serial.println("s,PM1_ug_m3,PM2_5_ug_m3,PM10_ug_m3,"
                 "n_0_3um_01L,n_2_5um_01L,tramas_malas");
}

void loop() {
  while (Serial1.available()) recibir(Serial1.read());
  if (Serial.available()) {
    char c = Serial.read();
    if (c == 's') { orden(0xE4, 0x00); Serial.println("# a dormir"); }
    if (c == 'w') {
      orden(0xE4, 0x01);
      tDespertar = millis();
      Serial.println("# despierto: 30 s de ventilador");
    }
  }
}
