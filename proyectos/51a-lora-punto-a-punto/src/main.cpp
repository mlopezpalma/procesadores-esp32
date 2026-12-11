// Capítulo 51, proyecto 51a: emisor y receptor LoRa punto a punto.
// Cada placa envía cada 10 s una trama de texto con su nombre y un
// contador, y escucha el resto del tiempo. De cada trama que recibe
// escribe el RSSI, la SNR y el error de frecuencia. Antes de volver a
// transmitir espera lo que exige un ciclo de trabajo del 1 %.
#include <Arduino.h>
#include "radio_placa.h"

constexpr uint32_t PERIODO_MS = 10000;   // una trama cada 10 s...
constexpr float CICLO_TRABAJO = 0.01f;   // ...sin pasar del 1 %

volatile bool hayAviso = false;          // lo pone la interrupción
bool transmitiendo = false;
uint32_t proximoEnvio = 0, contador = 0;
char nombre[8];

// DIO0 (SX1276) o DIO1 (SX1262): fin de emisión o trama recibida
void IRAM_ATTR alAviso() { hayAviso = true; }

void escuchar() {
  transmitiendo = false;
  int16_t e = radio.startReceive();
  if (e != RADIOLIB_ERR_NONE) Serial.printf("startReceive: %d\n", e);
}

void enviar() {
  char texto[32];
  int n = snprintf(texto, sizeof texto, "%s #%lu", nombre,
                   (unsigned long)contador++);
  uint32_t aire_ms = radio.getTimeOnAir(n) / 1000;
  transmitiendo = true;
  int16_t e = radio.startTransmit((uint8_t *)texto, n);
  Serial.printf("-> «%s» (%d B, %lu ms en el aire): %d\n", texto, n,
                (unsigned long)aire_ms, e);
  // Silencio mínimo para el 1 %: t_aire·(1/ciclo − 1)
  uint32_t silencio = aire_ms * (1.0f / CICLO_TRABAJO - 1.0f);
  proximoEnvio = millis() + max(PERIODO_MS, aire_ms + silencio);
}

void leerTrama() {
  uint8_t datos[256];
  size_t n = radio.getPacketLength();
  int16_t e = radio.readData(datos, n);
  if (e == RADIOLIB_ERR_NONE) {
    Serial.printf("<- «%.*s»  RSSI %.1f dBm  SNR %.2f dB  df %ld Hz\n",
                  (int)n, (char *)datos, radio.getRSSI(),
                  radio.getSNR(),
                  (long)radio.getFrequencyError());
  } else if (e == RADIOLIB_ERR_CRC_MISMATCH) {
    Serial.println("<- trama con CRC erróneo (colisión o señal débil)");
  } else {
    Serial.printf("<- readData: %d\n", e);
  }
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  // Dos últimos bytes de la MAC (getEfuseMac pone el primero abajo)
  snprintf(nombre, sizeof nombre, "%04X",
           (unsigned)((ESP.getEfuseMac() >> 32) & 0xFFFF));
  int16_t e = iniciarRadio();
  if (e != RADIOLIB_ERR_NONE) {
    Serial.printf("La radio no arranca (código %d): revisa pines\n", e);
    while (true) delay(1000);
  }
  Serial.printf("Nodo %s en %.3f MHz, SF%u, BW %lu kHz\n", nombre,
                FRECUENCIA_HZ / 1e6, FACTOR_SF,
                (unsigned long)(ANCHO_BANDA_HZ / 1000));
  radio.setIrqAction(alAviso);
  proximoEnvio = millis() + (esp_random() % PERIODO_MS);  // desfase
  escuchar();
}

void loop() {
  if (hayAviso) {
    hayAviso = false;
    if (transmitiendo) {
      radio.finishTransmit();
      escuchar();
    } else {
      leerTrama();
      radio.startReceive();
    }
  }
  if (!transmitiendo && (int32_t)(millis() - proximoEnvio) >= 0) {
    enviar();
  }
}
