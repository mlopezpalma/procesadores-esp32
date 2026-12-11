// Capítulo 23, proyecto b — Distancia, rumbo y geovalla.
// Calcula con la fórmula del haversine la distancia y el rumbo desde
// la posición actual hasta un destino fijo, la compara con la de
// TinyGPSPlus y vigila una geovalla circular de 50 m alrededor del
// punto de partida: si se sale, enciende el LED y avisa.
#include <Arduino.h>
#include <TinyGPSPlus.h>
#include "geo.h"
#include "gps_pines.h"

// LED de alarma con 330 Ω a GND
#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_LED = 2;   // de arranque, pero el DevKit
                             // ya lleva ahí su LED
#elif CONFIG_IDF_TARGET_ESP32S2
constexpr int PIN_LED = 21;
#elif CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_LED = 7;
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_LED = 0;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_LED = 11;
#else
constexpr int PIN_LED = 1;          // H2
#endif
// Destino de ejemplo: cámbialo por el tuyo (grados decimales)
constexpr double DESTINO_LAT = 41.38700, DESTINO_LON = 2.17000;
constexpr double RADIO_M = 50.0;        // radio de la geovalla
constexpr double HISTERESIS_M = 5.0;    // > ruido de la posición
constexpr double HDOP_MAX = 2.0;        // descarta fijos malos

TinyGPSPlus gps;
Geovalla valla{0, 0, RADIO_M, HISTERESIS_M};
bool vallaLista = false;
uint32_t ultimo = 0;

void setup() {
  Serial.begin(115200);
  delay(1500);
  pinMode(PIN_LED, OUTPUT);
  gpsSerie.begin(GPS_BAUDIOS, SERIAL_8N1, PIN_GPS_RX, PIN_GPS_TX);
}

void loop() {
  while (gpsSerie.available()) gps.encode(gpsSerie.read());
  if (millis() - ultimo < 1000) return;
  ultimo = millis();
  if (!gps.location.isValid() || gps.location.age() > 2000 ||
      gps.hdop.hdop() > HDOP_MAX) {
    Serial.println("Esperando un fijo bueno (HDOP <= 2)...");
    return;
  }
  double la = gps.location.lat(), lo = gps.location.lng();
  if (!vallaLista) {                 // el centro es el primer fijo
    valla.lat = la;
    valla.lon = lo;
    vallaLista = true;
    Serial.printf("Geovalla: centro %.6f %.6f, radio %.0f m\n", la,
                  lo, RADIO_M);
  }
  double d = distanciaHaversine(la, lo, DESTINO_LAT, DESTINO_LON);
  double dLib = TinyGPSPlus::distanceBetween(la, lo, DESTINO_LAT,
                                             DESTINO_LON);
  double r = rumboInicial(la, lo, DESTINO_LAT, DESTINO_LON);
  Serial.printf("Destino: %.1f m (TinyGPSPlus %.1f m), rumbo %.1f° "
                "%s\n", d, dLib, r, TinyGPSPlus::cardinal(r));
  double dc = distanciaHaversine(valla.lat, valla.lon, la, lo);
  if (valla.actualizar(la, lo)) {
    Serial.printf(">>> %s de la geovalla a %.1f m del centro\n",
                  valla.dentro ? "ENTRADA" : "SALIDA", dc);
  }
  digitalWrite(PIN_LED, valla.dentro ? LOW : HIGH);
}
