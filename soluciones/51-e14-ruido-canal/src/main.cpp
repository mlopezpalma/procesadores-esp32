// Capítulo 51, ejercicio 14: medir el ruido del canal con la radio.
// En recepción continua, sin trama en curso, el RSSI instantáneo es la
// potencia de ruido (más las interferencias) en el ancho de banda.
// Cada minuto se promedian 20 lecturas en milivatios y se imprimen en
// dBm junto al ruido térmico kTB de 125 kHz.
#include <Arduino.h>
#include "radio_placa.h"

constexpr uint32_t PERIODO_MS = 60000;
constexpr int LECTURAS = 20;
constexpr float KTB_125_DBM = -123.0f;   // −174 dBm/Hz + 51 dB

volatile bool hayTrama = false;
uint32_t ultimo = 0;

void IRAM_ATTR alAviso() { hayTrama = true; }  // solo una bandera

float rssiInstantaneo() {
#if defined(RADIO_SX1262)
  return radio.getRSSI(false);         // false: del canal, no de trama
#else
  return radio.getRSSI(false, true);   // sin volver a entrar en RX
#endif
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  int16_t e = iniciarRadio();
  if (e != RADIOLIB_ERR_NONE) {
    Serial.printf("La radio no arranca (código %d)\n", e);
    while (true) delay(1000);
  }
  radio.setIrqAction(alAviso);
  radio.startReceive();
}

void loop() {
  if (hayTrama) {                       // una trama falsea la medida
    hayTrama = false;
    uint8_t basura[256];
    radio.readData(basura, radio.getPacketLength());
    radio.startReceive();
  }
  if (millis() - ultimo < PERIODO_MS) return;
  ultimo = millis();
  double suma_mw = 0;
  for (int i = 0; i < LECTURAS; i++) {
    suma_mw += pow(10.0, rssiInstantaneo() / 10.0);   // media en mW
    delay(5);                                         // 100 ms en total
  }
  float ruido = 10.0f * log10f(suma_mw / LECTURAS);
  Serial.printf("Ruido %.1f dBm; kTB %.1f dBm; diferencia %.1f dB\n",
                ruido, KTB_125_DBM, ruido - KTB_125_DBM);
}
