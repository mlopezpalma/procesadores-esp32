// Ejercicio 49.10 — 49c que, además de enviar, imprime lo que
// recibe en el puerto 4949 (como el colector 49b).
// Base: 49c — Nodo que se une a la red de 49b y envía su temperatura.
// Usa el mismo dataset que 49b. Al arrancar se une como hijo
// (child) y, si es un FTD y hay menos de 16 routers, pide al líder
// un Router ID y pasa a router. Cada 10 s envía por UDP su
// temperatura al grupo multicast ff03::1 (todos los FTD y MED de la
// malla), puerto 4949. Desmonta el RLOC16 en Router ID y Child ID.
#include <Arduino.h>
#include "OThread.h"
#include "OThreadUDP.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

constexpr uint16_t PUERTO_DATOS = 4949;
constexpr uint32_t PERIODO_MS = 10000;
const uint8_t FF03_1[16] = {0xff, 0x03, 0, 0, 0, 0, 0, 0,
                            0,    0,    0, 0, 0, 0, 0, 0x01};
const IPAddress TODOS_MALLA(IPv6, FF03_1);   // ff03::1

OThreadUDP udp;
ot_device_role_t rolAnterior = OT_ROLE_DISABLED;
uint32_t ultimoEnvio = 0;
uint32_t secuencia = 0;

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

void mostrarRloc16() {
  uint16_t r = OThread.getRloc16();
  // RLOC16 = Router ID (6 bits) | 0 | Child ID (9 bits)
  Serial.printf("RLOC16=0x%04x -> Router ID %u, Child ID %u\n", r,
                r >> 10, r & 0x01FF);
}

void setup() {
  Serial.begin(115200);
  OThread.begin(false);
  unirse();
  udp.begin(PUERTO_DATOS);
  Serial.println("49c: uniéndose a " + String(RED_NOMBRE));
}

void loop() {
  ot_device_role_t rol = OThread.otGetDeviceRole();
  if (rol != rolAnterior) {
    Serial.printf("Cambio de rol: %s\n",
                  OThread.otGetStringDeviceRole());
    OThread.clearAllAddressCache();
    rolAnterior = rol;
    if (rol >= OT_ROLE_CHILD) {
      mostrarRloc16();
      Serial.printf("ML-EID %s\n",
                    OThread.getMeshLocalEid().toString().c_str());
    }
  }
  if (udp.parsePacket() > 0) {          // ¿datagrama en cola?
    char rx[128];
    int leidos = udp.read(rx, sizeof(rx) - 1);
    rx[leidos > 0 ? leidos : 0] = '\0';
    Serial.printf("UDP de [%s]:%u -> %s\n",
                  udp.remoteIP().toString().c_str(),
                  udp.remotePort(), rx);
  }
  bool unido = rol >= OT_ROLE_CHILD;   // hijo, router o líder
  if (unido && millis() - ultimoEnvio >= PERIODO_MS) {
    ultimoEnvio = millis();
    char texto[64];
    int n = snprintf(texto, sizeof(texto), "49c n=%lu t=%.2f",
                     (unsigned long)++secuencia, temperatureRead());
    udp.beginPacket(TODOS_MALLA, PUERTO_DATOS);
    udp.write((const uint8_t *)texto, n);
    bool ok = udp.endPacket();
    Serial.printf("Enviado (%s): %s\n", ok ? "ok" : "error", texto);
  }
  delay(10);
}
