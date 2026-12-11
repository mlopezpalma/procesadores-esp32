// Capítulo 23, proyecto d — Hora UTC con el pulso PPS.
// El flanco de subida del PPS marca el principio exacto de cada
// segundo UTC; la frase NMEA que llega después dice qué segundo era.
// El programa guarda el instante de cada flanco con esp_timer, pone
// en hora el reloj del sistema (settimeofday) y mide cuánto se
// desvía el cristal del ESP32, en partes por millón (ppm).
#include <Arduino.h>
#include <TinyGPSPlus.h>
#include <esp_timer.h>
#include <sys/time.h>
#include <time.h>
#include "gps_pines.h"

TinyGPSPlus gps;
volatile int64_t tPps = 0;       // µs de esp_timer en el último flanco
volatile uint32_t nPps = 0;      // flancos contados
bool enHora = false;
int64_t tPrimero = 0;            // para medir la deriva
uint32_t nPrimero = 0;

void IRAM_ATTR alPps() {         // rutina de interrupción: mínima
  tPps = esp_timer_get_time();
  nPps++;
}

time_t utcDelGps() {             // fecha y hora del GPS -> time_t
  struct tm t = {};
  t.tm_year = gps.date.year() - 1900;
  t.tm_mon = gps.date.month() - 1;
  t.tm_mday = gps.date.day();
  t.tm_hour = gps.time.hour();
  t.tm_min = gps.time.minute();
  t.tm_sec = gps.time.second();
  return mktime(&t);             // TZ = UTC0: mktime no corrige nada
}

void ponerEnHora() {
  int64_t flanco = tPps;               // copia: la ISR puede cambiarlo
  int64_t ahora = esp_timer_get_time();
  if (ahora - flanco > 900000) return;  // la frase no es de este pulso
  struct timeval tv;
  int64_t us = ahora - flanco;          // tiempo desde el flanco
  tv.tv_sec = utcDelGps() + us / 1000000;
  tv.tv_usec = us % 1000000;
  settimeofday(&tv, nullptr);
  enHora = true;
  Serial.printf("Reloj en hora: %ld s UTC (+%lld µs desde el PPS)\n",
                (long)tv.tv_sec, us);
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  setenv("TZ", "UTC0", 1);
  tzset();
  gpsSerie.begin(GPS_BAUDIOS, SERIAL_8N1, PIN_GPS_RX, PIN_GPS_TX);
  pinMode(PIN_PPS, INPUT);
  attachInterrupt(digitalPinToInterrupt(PIN_PPS), alPps, RISING);
}

void loop() {
  while (gpsSerie.available()) gps.encode(gpsSerie.read());
  if (gps.time.isUpdated() && gps.date.isValid() &&
      gps.date.year() > 2000 && nPps > 0 && !enHora) {
    ponerEnHora();
  }
  static uint32_t nVisto = 0;
  if (nPps == nVisto) return;          // nada nuevo
  nVisto = nPps;
  int64_t t = tPps;
  if (nPrimero == 0) {
    tPrimero = t;
    nPrimero = nVisto;
    return;
  }
  uint32_t n = nVisto - nPrimero;      // segundos UTC transcurridos
  if (n % 10 != 0) return;             // informe cada 10 s
  // Si el cristal fuera perfecto, esp_timer contaría n·10⁶ µs
  double ppm = ((t - tPrimero) - n * 1e6) / (n * 1e6) * 1e6;
  // Hora del sistema en el instante del flanco: debería ser un
  // segundo exacto; lo que sobra o falta es el desfase acumulado.
  struct timeval tv;
  gettimeofday(&tv, nullptr);
  int64_t sis = (int64_t)tv.tv_sec * 1000000 + tv.tv_usec -
                (esp_timer_get_time() - t);
  long desfase = sis % 1000000;
  if (desfase > 500000) desfase -= 1000000;
  Serial.printf("%lu s: deriva %+.2f ppm; desfase del reloj %+ld µs\n",
                n, ppm, desfase);
}
