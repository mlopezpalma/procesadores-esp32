// Capítulo 16, proyecto b — Emisor y receptor de infrarrojos NEC.
// Un canal RMT de transmisión modula a 38 kHz un LED infrarrojo y otro
// de recepción mide los pulsos que entrega un receptor TSOP38238. El
// programa envía cada 2 s una orden NEC, la recibe y la decodifica.
// Con -DPRUEBA_EN_BUCLE no hay portadora: basta un cable TX -> RX.
#include <Arduino.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_TX = 4;    // al transistor que mueve el LED IR
constexpr int PIN_RX = 18;   // salida del receptor TSOP
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_TX = 6;    // en el C6, 4 y 5 son de arranque
constexpr int PIN_RX = 7;
#else  // S2, S3, C3 y H2
constexpr int PIN_TX = 4;
constexpr int PIN_RX = 5;
#endif

constexpr uint32_t F_RMT = 1000000;   // tick de 1 µs
// Duraciones NEC en µs (ejemplo ir_nec_transceiver de ESP-IDF)
constexpr uint16_t CABECERA_ALTO = 9000, CABECERA_BAJO = 4500;
constexpr uint16_t BIT_ALTO = 560, CERO_BAJO = 560, UNO_BAJO = 1690;
constexpr uint16_t REPETIR_BAJO = 2250;
constexpr uint16_t MARGEN = 200;      // tolerancia al decodificar

static rmt_data_t tx[34];             // cabecera + 32 bits + final
static rmt_data_t rx[64];

static void simbolo(rmt_data_t &s, uint16_t alto, uint16_t bajo) {
  s.level0 = 1;
  s.duration0 = alto;
  s.level1 = 0;
  s.duration1 = bajo;
}

// Trama: dirección, ~dirección, orden y ~orden, LSB primero
static void codificar(uint8_t dir, uint8_t orden) {
  const uint32_t dato = dir | (uint32_t(uint8_t(~dir)) << 8) |
                        (uint32_t(orden) << 16) |
                        (uint32_t(uint8_t(~orden)) << 24);
  simbolo(tx[0], CABECERA_ALTO, CABECERA_BAJO);
  for (int k = 0; k < 32; k++) {
    const bool uno = (dato >> k) & 1;
    simbolo(tx[1 + k], BIT_ALTO, uno ? UNO_BAJO : CERO_BAJO);
  }
  simbolo(tx[33], BIT_ALTO, 0);       // pulso final; 0 = fin
}

static bool cerca(uint32_t medido, uint32_t esperado) {
  return medido + MARGEN >= esperado && medido <= esperado + MARGEN;
}

// Decodifica n símbolos recibidos. Devuelve 0 si es una trama
// correcta, 1 si es una repetición y -1 si no se entiende.
static int decodificar(size_t n, uint8_t &dir, uint8_t &orden) {
  // Se usan solo las duraciones: valen con el TSOP (activo a 0) y
  // con el cable de prueba (activo a 1)
  if (n >= 2 && cerca(rx[0].duration0, CABECERA_ALTO) &&
      cerca(rx[0].duration1, REPETIR_BAJO)) {
    return 1;
  }
  if (n < 33 || !cerca(rx[0].duration0, CABECERA_ALTO) ||
      !cerca(rx[0].duration1, CABECERA_BAJO)) {
    return -1;
  }
  uint32_t dato = 0;
  for (int k = 0; k < 32; k++) {
    const rmt_data_t &s = rx[1 + k];
    if (!cerca(s.duration0, BIT_ALTO)) return -1;
    if (cerca(s.duration1, UNO_BAJO)) dato |= 1UL << k;
    else if (!cerca(s.duration1, CERO_BAJO)) return -1;
  }
  dir = dato & 0xFF;
  orden = (dato >> 16) & 0xFF;
  const bool ok = uint8_t(dir ^ (dato >> 8)) == 0xFF &&
                  uint8_t(orden ^ (dato >> 24)) == 0xFF;
  return ok ? 0 : -1;
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  rmtInit(PIN_TX, RMT_TX_MODE, RMT_MEM_NUM_BLOCKS_1, F_RMT);
#ifndef PRUEBA_EN_BUCLE
  // Portadora de 38 kHz con un ciclo de trabajo del 33 %
  rmtSetCarrier(PIN_TX, true, false, 38000, 0.33);
#endif
  rmtInit(PIN_RX, RMT_RX_MODE, RMT_MEM_NUM_BLOCKS_1, F_RMT);
  rmtSetRxMinThreshold(PIN_RX, 1);       // ignora pulsos < 1 µs
  rmtSetRxMaxThreshold(PIN_RX, 12000);   // 12 ms quieto = fin
  Serial.printf("NEC: TX GPIO%d, RX GPIO%d\n", PIN_TX, PIN_RX);
}

void loop() {
  static uint8_t orden = 0;
  static uint32_t ultimo = 0;
  static bool armado = false;
  static size_t n;
  if (!armado) {
    // La recepción queda armada: el RMT la atiende sin la CPU
    n = RMT_SYMBOLS_OF(rx);
    rmtReadAsync(PIN_RX, rx, &n);
    armado = true;
  }
  if (millis() - ultimo >= 2000) {
    ultimo = millis();
    codificar(0x00, orden);
    rmtWrite(PIN_TX, tx, RMT_SYMBOLS_OF(tx), 200);
    Serial.printf("Enviado  dir=0x00 orden=0x%02X\n", orden);
    orden++;
  }
  if (!rmtReceiveCompleted(PIN_RX)) return;   // aún no hay trama
  armado = false;
  uint8_t d, o;
  switch (decodificar(n, d, o)) {
    case 0:
      Serial.printf("Recibido dir=0x%02X orden=0x%02X (%u simb.)\n",
                    d, o, unsigned(n));
      break;
    case 1:
      Serial.println("Recibido repetición");
      break;
    default:
      Serial.printf("Trama no válida (%u simb., cabecera %u/%u us)\n",
                    unsigned(n), rx[0].duration0, rx[0].duration1);
  }
}
