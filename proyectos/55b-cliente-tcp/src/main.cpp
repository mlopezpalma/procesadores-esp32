// Capítulo 55b — El ESP32 como cliente Modbus TCP con eModbus.
// Cada 2 s pide al servidor la tensión, la corriente y la potencia de
// un SDM120 (3 peticiones de la función 04). Sirve contra un SDM120
// detrás de una pasarela, contra la pasarela del 55c o contra el
// esclavo simulado del PC (python -m modbus.esclavo_simulado).
// Cliente asíncrono: las peticiones salen sin esperar a las respuestas
// (hasta 4 en vuelo) y cada respuesta llega a alDato() con su ficha.
#include <Arduino.h>
#include <ModbusClientTCPasync.h>
#include <WiFi.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif
#if defined(ETH_PHY_TYPE)
#include <ETH.h>
#endif

// Registros de entrada del SDM120 (manual de Eastron, V2.4)
constexpr uint16_t REG[3] = {0x0000, 0x0006, 0x000C};
constexpr const char* NOMBRE[3] = {"V", "A", "W"};
ModbusClientTCPasync* cliente = nullptr;
volatile bool conIP = false;
uint32_t enviadas = 0, recibidas = 0;

void alDato(ModbusMessage r, uint32_t ficha) {
  // r: unidad, función, contador (4) y dos registros, palabra alta 1.º
  const uint8_t* d = r.data();
  const uint32_t u = uint32_t(d[3]) << 24 | uint32_t(d[4]) << 16 |
                     uint32_t(d[5]) << 8 | d[6];
  float f;
  memcpy(&f, &u, sizeof f);
  Serial.printf("%9.3f %s  ", f, NOMBRE[ficha % 3]);
  if (ficha % 3 == 2) Serial.println();
  recibidas++;
}

void alError(Error e, uint32_t ficha) {
  ModbusError me(e);
  Serial.printf("\nficha %lu: %02X %s\n", (unsigned long)ficha,
                (int)me, (const char*)me);
}

void setup() {
  Serial.begin(115200);
  Network.onEvent([](arduino_event_id_t ev, arduino_event_info_t) {
    if (ev == ARDUINO_EVENT_ETH_GOT_IP ||
        ev == ARDUINO_EVENT_WIFI_STA_GOT_IP)
      conIP = true;
  });
#if defined(ETH_PHY_TYPE)
  ETH.begin();
#else
  WiFi.mode(WIFI_STA);
  if (strlen(WIFI_SSID)) WiFi.begin(WIFI_SSID, WIFI_CLAVE);
#endif
  IPAddress ip;
  ip.fromString(MODBUS_SERVIDOR);
  cliente = new ModbusClientTCPasync(ip, MODBUS_PUERTO);
  cliente->onDataHandler(alDato);
  cliente->onErrorHandler(alError);
  cliente->setTimeout(1000);             // ms por respuesta
  cliente->setIdleTimeout(10000);        // cierra la conexión ociosa
  cliente->setMaxInflightRequests(4);
}

void loop() {
  static uint32_t ultimo = 0, ficha = 0;
  if (!conIP || millis() - ultimo < 2000) return;
  ultimo = millis();
  for (int i = 0; i < 3; i++, ficha++) {
    // La ficha codifica qué registro es (ficha % 3)
    if (cliente->addRequest(ficha, MODBUS_UNIDAD, READ_INPUT_REGISTER,
                            REG[i], uint16_t(2)) == SUCCESS)
      enviadas++;
  }
  if (ficha % 30 == 0)
    Serial.printf("[enviadas %lu, recibidas %lu]\n",
                  (unsigned long)enviadas, (unsigned long)recibidas);
}
