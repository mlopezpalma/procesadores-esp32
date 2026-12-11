// GPS del nodo con la biblioteca de SparkFun v2: solo UBX, NAV-PVT a
// 1 Hz, y reserva por software entre despertares. En reserva el
// NEO-M8N conserva efemérides y reloj (30 µA a 3 V, hoja de datos).
#include "gps_nodo.h"
#include <SparkFun_u-blox_GNSS_Arduino_Library.h>
#include "pines.h"

static SFE_UBLOX_GNSS gnss;
static HardwareSerial& serieGps = Serial1;

bool iniciarGps() {
  serieGps.begin(GPS_BAUDIOS, SERIAL_8N1, PIN_GPS_RX, PIN_GPS_TX);
  if (!gnss.begin(serieGps)) return false;   // despierta si dormía
  gnss.setUART1Output(COM_TYPE_UBX);         // sin NMEA: menos bytes
  gnss.setNavigationFrequency(1);
  gnss.setAutoPVT(true);
  return true;
}

Fijo esperarFijo(uint32_t limiteMs) {
  Fijo f;
  const uint32_t t0 = millis();
  while (millis() - t0 < limiteMs) {
    if (!gnss.getPVT()) {           // espera el siguiente NAV-PVT
      delay(50);                    // nada más que hacer: es breve
      continue;
    }
    if (gnss.getFixType() < 3 || !gnss.getGnssFixOk()) continue;
    f.valido = true;
    f.lat = gnss.getLatitude() * 1e-7;
    f.lon = gnss.getLongitude() * 1e-7;
    f.altM = gnss.getAltitudeMSL() / 1000.0f;
    f.velKmh = gnss.getGroundSpeed() * 0.0036f;   // mm/s → km/h
    f.sats = gnss.getSIV();
    break;
  }
  f.msHastaFijo = millis() - t0;
  return f;
}

void reservaGps(uint32_t ms) {
  gnss.powerOff(ms);   // UBX-RXM-PMREQ: reserva durante ms
}
