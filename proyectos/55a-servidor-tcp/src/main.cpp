// Capítulo 55a — El ESP32 como servidor Modbus TCP con eModbus.
// Sirve en el puerto 502 el mismo mapa de registros que el esclavo
// RTU del 54b (include/mapa.h): cambia el transporte, no los datos.
// En la WT32-ETH01 usa el cable; en las demás placas, WiFi. El
// servidor asíncrono funciona igual con las dos interfaces porque
// las dos van por la misma pila TCP/IP (lwIP).
#include <Arduino.h>
#include <ModbusServerTCPasync.h>
#include <WiFi.h>
#include "mapa.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

#if defined(ETH_PHY_TYPE)                // la variante trae Ethernet
#include <ETH.h>
constexpr bool CABLE = true;
#else
constexpr bool CABLE = false;
#endif

constexpr uint16_t PUERTO = 502;         // puerto registrado de Modbus
constexpr uint8_t MAX_CLIENTES = 4;
constexpr uint32_t INACTIVIDAD_MS = 60000;  // cierra los mudos
ModbusServerTCPasync servidor;
volatile bool conIP = false, arrancar = false;

void alEvento(arduino_event_id_t ev, arduino_event_info_t) {
  if (ev == ARDUINO_EVENT_ETH_GOT_IP ||
      ev == ARDUINO_EVENT_WIFI_STA_GOT_IP)
    conIP = arrancar = true;
}

IPAddress ipLocal() {
#if defined(ETH_PHY_TYPE)
  return ETH.localIP();
#else
  return WiFi.localIP();
#endif
}

void setup() {
  Serial.begin(115200);
  Network.onEvent(alEvento);
#if defined(ETH_PHY_TYPE)
  ETH.begin();
#endif
  if (!CABLE && strlen(WIFI_SSID)) {
    WiFi.mode(WIFI_STA);
    WiFi.begin(WIFI_SSID, WIFI_CLAVE);
  }
  // Unidad 1, la habitual, y 255 (0xFF), la que recomienda la guía de
  // Modbus TCP para un equipo que no está detrás de una pasarela
  mapa::registrar(servidor, 1);
  mapa::registrar(servidor, 0xFF);
}

void loop() {
  static uint32_t ultimo = 0;
  if (arrancar) {
    arrancar = false;
    servidor.start(PUERTO, MAX_CLIENTES, INACTIVIDAD_MS);
    Serial.printf("Servidor Modbus TCP en %s:%u por %s\n",
                  ipLocal().toString().c_str(), PUERTO,
                  CABLE ? "cable" : "WiFi");
  }
  mapa::entradas[0] = mapa::bobinas[0];  // eco: se prueba sin pulsador
  if (millis() - ultimo < mapa::retencion[0]) return;
  ultimo = millis();
  const uint32_t s = millis() / 1000;
  mapa::lectura[0] = s >> 16;
  mapa::lectura[1] = s & 0xFFFF;
  mapa::lectura[3] = servidor.getMessageCount() & 0xFFFF;
  mapa::lectura[4] = int16_t(lroundf(temperatureRead() * 10));
}
