// Capítulo 73 — Estación meteorológica, nodo 73a. Cada 5 min:
// despierta, lanza las medidas lentas, conecta la WiFi mientras
// tanto, recoge las medidas, publica por MQTT con confirmación,
// apaga la radio, refresca la tinta electrónica y vuelve a dormir.
// El CO₂ llega con un ciclo de retraso: el SCD41 mide 5 s mientras
// el ESP32 duerme, y se lee en el despertar siguiente.
#include <Arduino.h>
#include <ArduinoJson.h>

#include "config.h"
#include "ha.h"
#include "pantalla.h"
#include "red.h"
#include "rtc.h"
#include "sensores.h"

RTC_DATA_ATTR EstadoRtc rtc;

static String cargaMedida(const Lectura& l, int rssi) {
  JsonDocument d;                     // un sensor que falta no va
  if (!isnan(l.t)) d["t"] = roundf(l.t * 100) / 100;
  if (!isnan(l.hr)) d["hr"] = roundf(l.hr * 10) / 10;
  if (!isnan(l.p)) d["p"] = roundf(l.p * 10) / 10;
  if (l.co2 > 0) d["co2"] = l.co2;
  if (!isnan(l.lux)) d["lux"] = roundf(l.lux * 10) / 10;
  d["vbat"] = roundf(l.vbat * 1000) / 1000;
  d["rssi"] = rssi;
  d["n"] = rtc.despertares;
  d["ms"] = rtc.msDespierto;          // lo despierto del anterior
  String texto;
  serializeJson(d, texto);
  return texto;
}

static bool enviar(const Lectura& l) {
  const String placa = red::idPlaca();
  const bool anunciar = rtc.anunciadoEn == 0 ||
      rtc.despertares - rtc.anunciadoEn >= ANUNCIO_CADA;
  if (anunciar && red::publicar(ha::tema(placa), ha::carga(placa)))
    rtc.anunciadoEn = rtc.despertares;
  const String carga = cargaMedida(l, red::rssi());
  Serial.println(carga);
  return red::publicar("libro/" + placa + "/meteo", carga) &&
         red::esperarConfirmaciones(PLAZO_MQTT_MS);
}

[[noreturn]] static void dormir(uint32_t t0) {
  pantalla::dormir();
  rtc.msDespierto = millis() - t0;
  Serial.printf("despierto %lu ms; a dormir\n",
                (unsigned long)rtc.msDespierto);
  Serial.flush();
  esp_sleep_enable_timer_wakeup((uint64_t)PERIODO_S * 1000000ULL);
  esp_deep_sleep_start();
}

void setup() {
  const uint32_t t0 = millis();
  Serial.begin(115200);
  if (rtc.magia != MAGIA) {           // arranque en frío
    memset(&rtc, 0, sizeof rtc);
    rtc.magia = MAGIA;
    for (float& v : rtc.historia) v = NAN;
  }
  rtc.despertares++;
  pantalla::soltar();
  sensores::iniciar(rtc.despertares == 1);
  sensores::lanzar();                 // BH1750 mide mientras...
  const bool conectado = red::conectar(PLAZO_WIFI_MS);  // ...conecta
  const Lectura l = sensores::leer();
  sensores::pedirCo2(l);              // el CO₂ del próximo ciclo
  const bool enviado = conectado && enviar(l);
  red::apagar();                      // radio fuera antes del panel
  rtc.historia[rtc.despertares % HISTORIA] = l.t;
  pantalla::mostrar(l, enviado);
  dormir(t0);
}

void loop() {}                        // no se llega nunca
