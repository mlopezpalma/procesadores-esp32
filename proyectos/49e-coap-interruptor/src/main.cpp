// 49e — Interruptor CoAP sobre Thread con el pulsador BOOT.
// Cada pulsación invierte la luz de todas las lámparas 49d: envía
// un PUT no confirmable al grupo multicast ff03::abcd (no espera
// respuesta). Antirrebote con millis(), sin delay() largos.
#include <Arduino.h>
#include "OThread.h"
#include "OThreadCoAP.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

constexpr uint8_t PIN_BOTON = 9;          // BOOT en C6 y H2 DevKit
constexpr uint32_t REBOTE_MS = 50;

const uint8_t GRUPO_BYTES[16] = {0xff, 0x03, 0, 0, 0, 0, 0, 0,
                                 0,    0,    0, 0, 0, 0, 0xab, 0xcd};
const IPAddress GRUPO(IPv6, GRUPO_BYTES);   // ff03::abcd

OThreadCoAPClient coap;
bool luz = false;
int lecturaAnterior = HIGH;
int estadoEstable = HIGH;
uint32_t cambio = 0;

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
  pinMode(PIN_BOTON, INPUT_PULLUP);       // pulsado = LOW
  OThread.begin(false);
  unirse();
  coap.setConfirmable(false);             // multicast: sin ACK
  Serial.println("49e: pulsa BOOT para encender o apagar");
}

void loop() {
  int lectura = digitalRead(PIN_BOTON);
  if (lectura != lecturaAnterior) {
    cambio = millis();
    lecturaAnterior = lectura;
  }
  if (millis() - cambio > REBOTE_MS && lectura != estadoEstable) {
    estadoEstable = lectura;
    if (estadoEstable == LOW) {             // flanco de bajada
      if (OThread.otGetDeviceRole() < OT_ROLE_CHILD) {
        Serial.println("Aún no estoy en la red");
      } else {
        luz = !luz;
        bool ok = coap.sendNonBlocking(GRUPO, OT_COAP_REQ_PUT, "luz",
                                       luz ? "1" : "0");
        Serial.printf("PUT luz=%d a ff03::abcd: %s\n", luz,
                      ok ? "enviado" : "error");
      }
    }
  }
  delay(5);
}
