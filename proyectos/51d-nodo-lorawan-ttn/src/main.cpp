// Capítulo 51, proyecto 51d: nodo LoRaWAN en The Things Network.
// Se une por OTAA y cada 10 min envía 5 bytes: temperatura del chip en
// centésimas de grado (int16), tensión de batería en mV (uint16) y un
// contador (uint8). Lleva la cuenta del tiempo en el aire del día para
// no pasar de los 30 s de la política de uso justo de TTN.
#include <Arduino.h>
#include "radio_placa.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

constexpr uint32_t PERIODO_MS = 10UL * 60 * 1000;   // 10 min
constexpr uint32_t CUOTA_DIARIA_MS = 30000;         // uso justo de TTN
constexpr uint8_t PUERTO_F = 1;
#if defined(PLACA_HELTEC_V3)
constexpr int PIN_BATERIA = 1, PIN_ADC_CTRL = 37;  // de Meshtastic
#endif

uint64_t joinEUI = LORAWAN_JOIN_EUI, devEUI = LORAWAN_DEV_EUI;
uint8_t appKey[] = LORAWAN_APP_KEY, nwkKey[] = LORAWAN_NWK_KEY;
LoRaWANNode nodo(&radio, &EU868);
uint32_t ultimoEnvio = 0, inicioDia = 0, aireHoyMs = 0;
uint8_t contador = 0;

uint16_t bateriaMilivoltios() {
#if defined(PLACA_HELTEC_V3)
  // Divisor con factor 4,9·1,045, activo con ADC_CTRL a nivel bajo
  pinMode(PIN_ADC_CTRL, OUTPUT);
  digitalWrite(PIN_ADC_CTRL, LOW);
  uint32_t mv = analogReadMilliVolts(PIN_BATERIA) * 4.9f * 1.045f;
  digitalWrite(PIN_ADC_CTRL, HIGH);
  return mv;
#else
  return 0;                               // sin medida en esta placa
#endif
}

void enviar() {
  int16_t t = lroundf(temperatureRead() * 100);  // del chip
  uint16_t mv = bateriaMilivoltios();
  uint8_t carga[5] = {uint8_t(t >> 8), uint8_t(t), uint8_t(mv >> 8),
                      uint8_t(mv), contador++};
  int16_t e = nodo.sendReceive(carga, sizeof carga, PUERTO_F);
  aireHoyMs += nodo.getLastToA();
  if (e < RADIOLIB_ERR_NONE) {
    Serial.printf("Subida fallida: %d\n", e);
  } else {
    Serial.printf("Subida %u: %.2f °C, %u mV; %s; aire hoy %lu ms\n",
                  contador - 1, t / 100.0f, mv,
                  e > 0 ? "con bajada" : "sin bajada",
                  (unsigned long)aireHoyMs);
  }
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  int16_t e = iniciarRadio();
  if (e == RADIOLIB_ERR_NONE) {
    e = nodo.beginOTAA(joinEUI, devEUI, nwkKey, appKey);
  }
  if (e != RADIOLIB_ERR_NONE) {
    Serial.printf("Radio o claves: código %d\n", e);
    while (true) delay(1000);
  }
  Serial.println("Uniéndose a la red (OTAA)...");
  while ((e = nodo.activateOTAA()) != RADIOLIB_LORAWAN_NEW_SESSION) {
    Serial.printf("Sin unión (%d); reintento en 1 min\n", e);
    delay(60000);                // aún no hay nada más que hacer
  }
  Serial.printf("Unido. DevAddr %08lX\n",
                (unsigned long)nodo.getDevAddr());
  ultimoEnvio = millis() - PERIODO_MS;    // primera subida ya
}

void loop() {
  if (millis() - inicioDia >= 86400000UL) {   // cambia el día
    inicioDia = millis();
    aireHoyMs = 0;
  }
  if (millis() - ultimoEnvio >= PERIODO_MS) {
    ultimoEnvio = millis();
    if (aireHoyMs < CUOTA_DIARIA_MS) enviar();
    else Serial.println("Cuota diaria de aire agotada: no se envía");
  }
}
