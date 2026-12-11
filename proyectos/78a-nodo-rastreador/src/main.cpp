// Capítulo 78, proyecto 78a — Nodo rastreador GPS por LoRa.
// Cada despertar: posición del GPS, geovalla, decisión de envío
// (planificador.h) y vuelta al deep sleep. Lo que debe recordarse
// entre despertares vive en la memoria RTC (RTC_DATA_ATTR).
#include <Arduino.h>
#include "carga.h"
#include "envio.h"
#include "geovalla.h"
#include "gps_nodo.h"
#include "pines.h"
#include "planificador.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

constexpr uint32_t FIJO_FRIO_MS = 120000;   // primer arranque
constexpr uint32_t FIJO_CALIENTE_MS = 15000;
constexpr int32_t TOA_INICIAL_MS = 62;      // 24 B a SF7 (cap78.py)

RTC_DATA_ATTR bool arrancado = false;
RTC_DATA_ATTR rastreo::EstadoEnvio est;
RTC_DATA_ATTR rastreo::Geovalla valla;
RTC_DATA_ATTR double latEnv = 0, lonEnv = 0;  // último envío
RTC_DATA_ATTR bool alarmaPendiente = false;
RTC_DATA_ATTR int32_t toaMs = TOA_INICIAL_MS;
RTC_DATA_ATTR int32_t dormido = 0;            // s del último sueño

int bateriaMv() {
  if (PIN_BATERIA < 0) return 0;              // sin medida (T-Beam)
  return analogReadMilliVolts(PIN_BATERIA) * 2;   // divisor 1:2
}

void dormir(int32_t s) {
  dormido = s;
  dormirRadio();
  reservaGps(s > 3 ? (s - 2) * 1000UL : 1000);  // despierta antes
  Serial.printf("# a dormir %ld s\n", (long)s);
  Serial.flush();
  esp_sleep_enable_timer_wakeup(uint64_t(s) * 1000000ULL);
  esp_deep_sleep_start();
}

void setup() {
  Serial.begin(115200);
  if (!arrancado) {                 // arranque en frío
    valla = rastreo::Geovalla{VALLA_LAT, VALLA_LON, VALLA_RADIO, 20,
                              false};
  } else {
    est.t += dormido;               // el reloj del planificador
  }
  const uint32_t t0 = millis();
  if (!iniciarGps()) Serial.println("# el GPS no contesta");
  const Fijo f =
      esperarFijo(arrancado ? FIJO_CALIENTE_MS : FIJO_FRIO_MS);
  arrancado = true;
  double movido = 0;
  if (f.valido) {
    if (valla.actualizar(f.lat, f.lon) != rastreo::NADA)
      alarmaPendiente = true;
    rastreo::Geovalla ref{latEnv, lonEnv, 0, 0, false};
    movido = ref.distancia(f.lat, f.lon);
  }
  est.t += (millis() - t0) / 1000;
  const rastreo::Decision d =
      rastreo::decidir(est, rastreo::Reglas{}, toaMs, movido,
                       alarmaPendiente);
  Serial.printf("# fijo %d en %lu ms, movido %.0f m, motivo %d\n",
                f.valido, (unsigned long)f.msHastaFijo, movido,
                d.motivo);
  if (d.enviar && iniciarEnvio()) {
    uint8_t ban = (f.valido ? rastreo::FIJO : 0) |
                  (valla.fuera ? rastreo::FUERA : 0) |
                  (movido > rastreo::Reglas{}.dMov ? rastreo::MOVIMIENTO
                                                    : 0) |
                  (alarmaPendiente ? rastreo::ALARMA : 0);
    uint8_t carga[rastreo::LARGO];
    rastreo::codificar(f.lat, f.lon, f.altM, f.velKmh, bateriaMv(), ban,
                       f.sats, carga);
    const int32_t toa = enviar(carga, sizeof carga);
    if (toa > 0) {
      toaMs = toa;                  // el ADR puede haber cambiado el SF
      alarmaPendiente = false;
      if (f.valido) { latEnv = f.lat; lonEnv = f.lon; }
    }
    Serial.printf("# enviado: %ld ms en el aire\n", (long)toa);
  }
  dormir(d.dormir);
}

void loop() {}
