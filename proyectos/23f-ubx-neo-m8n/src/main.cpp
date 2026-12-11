// Capítulo 23, proyecto f — NEO-M8N en UBX con la biblioteca de
// SparkFun (v2; la v3 no admite los módulos M8).
// Deja solo GPS (la hoja de datos del NEO-M8N da 10 Hz con una
// constelación y 5 Hz con GPS + GLONASS), pide 10 soluciones por
// segundo en UBX-NAV-PVT, sin NMEA, y con la orden «a» activa o
// desactiva el modo de ahorro de energía del receptor.
#include <Arduino.h>
#include <SparkFun_u-blox_GNSS_Arduino_Library.h>
#include "gps_pines.h"

constexpr uint8_t FREC_HZ = 10;
SFE_UBLOX_GNSS gnss;
bool ahorro = false;
uint32_t nPvt = 0, t0 = 0;

void setup() {
  Serial.begin(115200);
  delay(1500);
  gpsSerie.begin(GPS_BAUDIOS, SERIAL_8N1, PIN_GPS_RX, PIN_GPS_TX);
  if (!gnss.begin(gpsSerie)) {
    Serial.println("El módulo no contesta en UBX (¿es un u-blox?)");
    while (true) delay(1000);
  }
  gnss.setUART1Output(COM_TYPE_UBX);        // fuera NMEA: menos bytes
  gnss.enableGNSS(false, SFE_UBLOX_GNSS_ID_GLONASS);
  gnss.setNavigationFrequency(FREC_HZ);
  gnss.setAutoPVT(true);                    // NAV-PVT sin pedirlo
  Serial.printf("Frecuencia de navegación: %u Hz\n",
                gnss.getNavigationFrequency());
  t0 = millis();
}

void loop() {
  if (gnss.getPVT()) {                      // ¿llegó un NAV-PVT nuevo?
    nPvt++;
    if (nPvt % FREC_HZ == 0) {              // imprime una de cada N
      Serial.printf("fix %u  sat %u  lat %.7f  lon %.7f  "
                    "v %.2f m/s  rumbo %.1f°\n",
                    gnss.getFixType(), gnss.getSIV(),
                    gnss.getLatitude() * 1e-7,
                    gnss.getLongitude() * 1e-7,
                    gnss.getGroundSpeed() / 1000.0,
                    gnss.getHeading() * 1e-5);
    }
  }
  if (millis() - t0 >= 5000) {
    Serial.printf("PVT por segundo: %.1f\n", nPvt / 5.0);
    nPvt = 0;
    t0 = millis();
  }
  if (Serial.available() && Serial.read() == 'a') {
    ahorro = !ahorro;
    bool ok = gnss.powerSaveMode(ahorro);   // UBX-CFG-RXM
    Serial.printf("Ahorro de energía %s: %s\n", ahorro ? "sí" : "no",
                  ok ? "aceptado" : "rechazado");
  }
}
