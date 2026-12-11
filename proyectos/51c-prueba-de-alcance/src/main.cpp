// Capítulo 51, proyecto 51c: prueba de alcance con GPS y microSD.
// La baliza es una placa con el 51a, que emite «XXXX #n» cada 10 s.
// Este receptor móvil escucha, lee la posición del GPS y añade a
// /ALCANCE.CSV una línea por trama:  ms,seq,lat,lon,alt_m,sats,rssi,snr
// El programa python/lora/alcance.py dibuja el CSV sobre un mapa.
#include <Arduino.h>
#include <SD.h>
#include <TinyGPSPlus.h>
#include "radio_placa.h"
#include "alcance_pines.h"

SPIClass spiSD(HSPI);                    // segundo bus SPI, solo la SD
HardwareSerial gpsSerie(1);
TinyGPSPlus gps;
volatile bool hayTrama = false;
uint32_t lineas = 0;

void IRAM_ATTR alAviso() { hayTrama = true; }

// Extrae el número de «XXXX #n»; −1 si la trama no es de una baliza.
long secuencia(const char *txt, size_t n) {
  const char *p = (const char *)memchr(txt, '#', n);
  return p ? strtol(p + 1, nullptr, 10) : -1;
}

void guardar(long seq, float rssi, float snr) {
  File f = SD.open("/ALCANCE.CSV", FILE_APPEND);
  if (!f) {
    Serial.println("No se puede escribir en la SD");
    return;
  }
  bool hayFijo = gps.location.isValid() && gps.location.age() < 3000;
  f.printf("%lu,%ld,%.6f,%.6f,%.1f,%lu,%.1f,%.2f\n",
           (unsigned long)millis(), seq,
           hayFijo ? gps.location.lat() : 0.0,
           hayFijo ? gps.location.lng() : 0.0, gps.altitude.meters(),
           hayFijo ? (unsigned long)gps.satellites.value() : 0UL, rssi,
           snr);
  f.close();                   // cerrar: un corte no pierde nada
  lineas++;
  Serial.printf("#%ld  RSSI %.1f  SNR %.2f  %s (%lu líneas)\n", seq,
                rssi, snr, hayFijo ? "con posición" : "SIN posición",
                (unsigned long)lineas);
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  gpsSerie.begin(GPS_BAUDIOS, SERIAL_8N1, PIN_GPS_RX, PIN_GPS_TX);
  spiSD.begin(PIN_SD_SCK, PIN_SD_MISO, PIN_SD_MOSI, PIN_SD_CS);
  if (!SD.begin(PIN_SD_CS, spiSD, 10000000)) {
    Serial.println("No hay tarjeta SD (revisa CS y el formato FAT32)");
    while (true) delay(1000);
  }
  if (!SD.exists("/ALCANCE.CSV")) {
    File f = SD.open("/ALCANCE.CSV", FILE_WRITE);
    f.println("ms,seq,lat,lon,alt_m,sats,rssi_dbm,snr_db");
    f.close();
  }
  int16_t e = iniciarRadio();
  if (e != RADIOLIB_ERR_NONE) {
    Serial.printf("La radio no arranca (código %d)\n", e);
    while (true) delay(1000);
  }
  radio.setIrqAction(alAviso);
  radio.startReceive();
  Serial.println("Escuchando a la baliza; sal a caminar");
}

void loop() {
  while (gpsSerie.available()) gps.encode(gpsSerie.read());
  if (!hayTrama) return;
  hayTrama = false;
  char txt[64];
  size_t n = min(radio.getPacketLength(), sizeof txt);
  int16_t e = radio.readData((uint8_t *)txt, n);
  float rssi = radio.getRSSI(), snr = radio.getSNR();
  radio.startReceive();
  if (e != RADIOLIB_ERR_NONE) return;     // las tramas rotas no cuentan
  long seq = secuencia(txt, n);
  if (seq >= 0) guardar(seq % 65536, rssi, snr);
}
