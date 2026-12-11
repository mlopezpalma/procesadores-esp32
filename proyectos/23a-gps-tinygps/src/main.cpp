// Capítulo 23, proyecto a — GPS con TinyGPSPlus.
// Lee las frases NMEA del módulo por la UART1, las pasa a
// TinyGPSPlus y, una vez por segundo, imprime la posición, la
// altitud, la velocidad, el rumbo, los satélites, el HDOP y la hora
// UTC. Con la orden «c» por el monitor serie alterna el modo
// «crudo», que reenvía las frases tal como llegan.
#include <Arduino.h>
#include <TinyGPSPlus.h>
#include "gps_pines.h"

TinyGPSPlus gps;
bool modoCrudo = false;
uint32_t ultimoInforme = 0;

void imprimirInforme() {
  if (!gps.location.isValid()) {
    Serial.printf("Sin posición. Satélites: %lu  Caracteres: %lu  "
                  "Frases con error de suma: %lu\n",
                  gps.satellites.value(), gps.charsProcessed(),
                  gps.failedChecksum());
    return;
  }
  Serial.printf("Lat %.6f  Lon %.6f  Alt %.1f m  (edad %lu ms)\n",
                gps.location.lat(), gps.location.lng(),
                gps.altitude.meters(), gps.location.age());
  Serial.printf("Velocidad %.1f km/h  Rumbo %.1f°  Sat %lu  "
                "HDOP %.1f\n",
                gps.speed.kmph(), gps.course.deg(),
                gps.satellites.value(), gps.hdop.hdop());
  if (gps.date.isValid() && gps.time.isValid()) {
    Serial.printf("UTC %04d-%02d-%02d %02d:%02d:%02d\n",
                  gps.date.year(), gps.date.month(), gps.date.day(),
                  gps.time.hour(), gps.time.minute(),
                  gps.time.second());
  }
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  // UART1 a 9600 baudios, 8N1, en los pines de gps_pines.h
  gpsSerie.begin(GPS_BAUDIOS, SERIAL_8N1, PIN_GPS_RX, PIN_GPS_TX);
  Serial.printf("\nGPS en RX=%d TX=%d a %lu baudios\n", PIN_GPS_RX,
                PIN_GPS_TX, GPS_BAUDIOS);
}

void loop() {
  // Cada carácter que llega se entrega al analizador. No se bloquea:
  // available() solo dice cuántos bytes hay ya en la FIFO.
  while (gpsSerie.available()) {
    char c = gpsSerie.read();
    gps.encode(c);
    if (modoCrudo) Serial.write(c);
  }
  if (Serial.available() && Serial.read() == 'c') {
    modoCrudo = !modoCrudo;
  }
  if (!modoCrudo && millis() - ultimoInforme >= 1000) {
    ultimoInforme = millis();
    imprimirInforme();
  }
  if (millis() > 10000 && gps.charsProcessed() < 10) {
    Serial.println("No llegan datos: revisa TX del GPS -> RX del "
                   "ESP32 y los baudios");
    delay(2000);
  }
}
