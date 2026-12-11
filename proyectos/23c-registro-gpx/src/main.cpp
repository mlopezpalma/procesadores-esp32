// Capítulo 23, proyecto c — Registro GPX en la tarjeta microSD.
// Guarda la ruta en un archivo GPX 1.1 que abren el programa de
// Python del capítulo, Google Earth o cualquier visor de mapas.
// Añade un punto cada 5 s o cuando te mueves más de 5 m, y después
// de cada punto reescribe el cierre del archivo: si se corta la
// alimentación, lo grabado sigue siendo un GPX válido.
#include <Arduino.h>
#include <SD.h>
#include <SPI.h>
#include <TinyGPSPlus.h>
#include "gps_pines.h"

#if CONFIG_IDF_TARGET_ESP32H2
// En el H2 el MOSI por defecto (25) es pin de arranque
constexpr int PIN_SCK = 4, PIN_MISO = 5, PIN_MOSI = 3, PIN_CS = 1;
#else
// Pines SPI por defecto de la placa (pins_arduino.h)
constexpr int PIN_SCK = SCK, PIN_MISO = MISO, PIN_MOSI = MOSI,
              PIN_CS = SS;
#endif
constexpr uint32_t PERIODO_MS = 5000;   // un punto cada 5 s...
constexpr double PASO_M = 5.0;          // ...o cada 5 m recorridos

const char *CIERRE = "</trkseg></trk></gpx>\n";
TinyGPSPlus gps;
File gpx;
char nombre[32];
uint32_t ultimoPunto = 0, puntos = 0;
double latAnt = 0, lonAnt = 0;

bool abrirGpx() {
  snprintf(nombre, sizeof nombre, "/ruta-%04d%02d%02d-%02d%02d.gpx",
           gps.date.year(), gps.date.month(), gps.date.day(),
           gps.time.hour(), gps.time.minute());
  File f = SD.open(nombre, FILE_WRITE);
  if (!f) return false;
  f.print("<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
          "<gpx version=\"1.1\" creator=\"Libro ESP32\" "
          "xmlns=\"http://www.topografix.com/GPX/1/1\">\n"
          "<trk><name>ESP32</name><trkseg>\n");
  f.print(CIERRE);
  f.close();
  gpx = SD.open(nombre, "r+");   // lectura y escritura con seek
  return (bool)gpx;
}

void anadirPunto(double la, double lo) {
  // Se retrocede hasta el cierre, se escribe el punto y se vuelve
  // a escribir el cierre detrás.
  gpx.seek(gpx.size() - strlen(CIERRE));
  gpx.printf("<trkpt lat=\"%.6f\" lon=\"%.6f\"><ele>%.1f</ele>"
             "<time>%04d-%02d-%02dT%02d:%02d:%02dZ</time></trkpt>\n",
             la, lo, gps.altitude.meters(), gps.date.year(),
             gps.date.month(), gps.date.day(), gps.time.hour(),
             gps.time.minute(), gps.time.second());
  gpx.print(CIERRE);
  gpx.flush();          // a la tarjeta ya: un corte no pierde nada
  puntos++;
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  gpsSerie.begin(GPS_BAUDIOS, SERIAL_8N1, PIN_GPS_RX, PIN_GPS_TX);
  SPI.begin(PIN_SCK, PIN_MISO, PIN_MOSI, PIN_CS);
  if (!SD.begin(PIN_CS, SPI, 10000000)) {
    Serial.println("No hay tarjeta SD (revisa CS y el formato FAT32)");
    while (true) delay(1000);
  }
  Serial.println("SD lista; esperando posición y fecha...");
}

void loop() {
  while (gpsSerie.available()) gps.encode(gpsSerie.read());
  bool fijo = gps.location.isValid() && gps.date.isValid() &&
              gps.date.year() > 2000 && gps.location.age() < 2000;
  if (!fijo) return;
  if (!gpx && !abrirGpx()) {
    Serial.println("No se pudo crear el archivo");
    delay(5000);
    return;
  }
  double la = gps.location.lat(), lo = gps.location.lng();
  double d = TinyGPSPlus::distanceBetween(la, lo, latAnt, lonAnt);
  if (millis() - ultimoPunto >= PERIODO_MS || d >= PASO_M) {
    ultimoPunto = millis();
    latAnt = la;
    lonAnt = lo;
    anadirPunto(la, lo);
    Serial.printf("%s: punto %lu  %.6f %.6f\n", nombre, puntos, la,
                  lo);
  }
}
