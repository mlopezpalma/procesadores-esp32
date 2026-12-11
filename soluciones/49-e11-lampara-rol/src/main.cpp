// Ejercicio 49.11 — 49d con un tercer recurso, «rol» (GET).
// Base: 49d — Lámpara CoAP sobre Thread: LED y temperatura.
// Se une a la red del libro y sirve dos recursos CoAP (RFC 7252)
// en el puerto 5683:
//   luz   GET -> "0"/"1"   PUT "0"/"1" -> 2.04 Changed
//   temp  GET -> "23.50" (°C del sensor interno del chip)
// Además escucha el grupo ff03::abcd, al que 49e manda sus órdenes
// por multicast. A una orden multicast no se responde (RFC 7252
// §8.2): si contestaran todas las lámparas, inundarían la malla.
#include <Arduino.h>
#include "OThread.h"
#include "OThreadCoAP.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

#if CONFIG_IDF_TARGET_ESP32C6
constexpr uint8_t PIN_LED = 18;   // LED externo con 330 Ω
#else
constexpr uint8_t PIN_LED = 10;   // ESP32-H2
#endif

const uint8_t GRUPO_BYTES[16] = {0xff, 0x03, 0, 0, 0, 0, 0, 0,
                                 0,    0,    0, 0, 0, 0, 0xab, 0xcd};
const IPAddress GRUPO(IPv6, GRUPO_BYTES);   // ff03::abcd

volatile bool luzPedida = false;   // la escribe la tarea de OpenThread
bool luzMostrada = false;          // la gestiona loop()

void recursoLuz(OThreadCoAPRequest &pet, OThreadCoAPResponse &resp,
                void *) {
  const bool responder = !pet.isMulticast();
  if (pet.method() == OT_COAP_REQ_GET) {
    if (responder) {
      resp.setCode(OT_COAP_RESP_OK);
      resp.setPayload(luzPedida ? "1" : "0");
      resp.send();
    }
    return;
  }
  if (pet.method() == OT_COAP_REQ_PUT) {
    String cuerpo = pet.payloadString();
    char c = cuerpo.length() ? cuerpo.charAt(cuerpo.length() - 1) : 0;
    if (c != '0' && c != '1') {
      if (responder) {
        resp.setCode(OT_COAP_RESP_BAD_REQUEST);
        resp.send();
      }
      return;
    }
    luzPedida = (c == '1');    // solo anota: el LED lo mueve loop()
    if (responder) {
      resp.setCode(OT_COAP_RESP_CHANGED);
      resp.setPayload(luzPedida ? "1" : "0");
      resp.send();
    }
  }
}

void recursoTemp(OThreadCoAPRequest &pet, OThreadCoAPResponse &resp,
                 void *) {
  if (pet.isMulticast()) return;
  char texto[16];
  snprintf(texto, sizeof(texto), "%.2f", temperatureRead());
  resp.setCode(OT_COAP_RESP_OK);
  resp.setPayload(texto);
  resp.send();
}

// GET rol -> "leader", "router", "child"... (texto de la pila)
void recursoRol(OThreadCoAPRequest &pet, OThreadCoAPResponse &resp,
                void *) {
  if (pet.isMulticast()) return;
  resp.setCode(OT_COAP_RESP_OK);
  resp.setPayload(OThread.otGetStringDeviceRole());
  resp.send();
}

void unirse() {
  DataSet ds;
  ds.initNew();
  ds.setNetworkName(RED_NOMBRE);
  ds.setChannel(RED_CANAL);
  ds.setPanId(RED_PANID);
  ds.setExtendedPanId(RED_XPANID);
  ds.setNetworkKey(RED_CLAVE);
  OThread.commitDataSet(ds);
  OThread.networkInterfaceUp();
  OThread.start();
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_LED, OUTPUT);
  digitalWrite(PIN_LED, LOW);
  OThread.begin(false);
  unirse();
  Serial.print("49d: esperando a la red");
  while (OThread.otGetDeviceRole() < OT_ROLE_CHILD) {
    Serial.print('.');
    delay(500);              // solo en el arranque
  }
  Serial.printf("\nUnido como %s\n", OThread.otGetStringDeviceRole());
  OThreadCoAPServer.on("luz", OT_COAP_METHOD_GET | OT_COAP_METHOD_PUT,
                       recursoLuz);
  OThreadCoAPServer.on("temp", OT_COAP_METHOD_GET, recursoTemp);
  OThreadCoAPServer.on("rol", OT_COAP_METHOD_GET, recursoRol);
  OThreadCoAPServer.begin();
  OThreadCoAPServer.joinMulticastGroup(GRUPO);
  Serial.printf("CoAP en coap://[%s]/luz y /temp\n",
                OThread.getMeshLocalEid().toString().c_str());
}

void loop() {
  if (luzPedida != luzMostrada) {
    luzMostrada = luzPedida;
    digitalWrite(PIN_LED, luzMostrada ? HIGH : LOW);
    Serial.printf("Luz %s\n", luzMostrada ? "encendida" : "apagada");
  }
  delay(10);
}
