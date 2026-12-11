// 49b — Nodo que forma la red Thread del libro y recoge datos UDP.
// Crea el dataset operativo (nombre, canal, PAN ID, XPAN ID y
// clave), arranca Thread y, como ningún otro nodo tiene la red,
// se elige líder. Escucha en el puerto UDP 4949 los datos que
// envían 49c (por multicast ff03::1) y 49f (por unicast) y los
// imprime con la dirección IPv6 de origen.
#include <Arduino.h>
#include "OThread.h"
#include "OThreadUDP.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

constexpr uint16_t PUERTO_DATOS = 4949;   // UDP del colector
constexpr uint32_t INFORME_MS = 10000;    // estado cada 10 s

OThreadUDP udp;
ot_device_role_t rolAnterior = OT_ROLE_DISABLED;
uint32_t ultimoInforme = 0;

void formarRed() {
  DataSet ds;
  ds.initNew();                  // valores aleatorios de partida
  ds.setNetworkName(RED_NOMBRE);
  ds.setChannel(RED_CANAL);
  ds.setPanId(RED_PANID);
  ds.setExtendedPanId(RED_XPANID);
  ds.setNetworkKey(RED_CLAVE);
  OThread.commitDataSet(ds);     // dataset operativo activo
  OThread.networkInterfaceUp();  // equivale a «ifconfig up»
  OThread.start();               // equivale a «thread start»
}

void informe() {
  Serial.printf("rol=%s RLOC16=0x%04x canal=%u PAN=0x%04x\n",
                OThread.otGetStringDeviceRole(), OThread.getRloc16(),
                OThread.getChannel(), OThread.getPanId());
  Serial.printf("  ML-EID %s\n",
                OThread.getMeshLocalEid().toString().c_str());
  Serial.printf("  RLOC   %s\n", OThread.getRloc().toString().c_str());
  Serial.printf("  líder  %s\n",
                OThread.getLeaderRloc().toString().c_str());
}

void setup() {
  Serial.begin(115200);
  OThread.begin(false);   // sin reanudar: siempre el dataset de aquí
  formarRed();
  if (!udp.begin(PUERTO_DATOS)) {
    Serial.println("No se pudo abrir el puerto UDP");
  }
  Serial.println("49b: formando la red " + String(RED_NOMBRE));
}

void loop() {
  ot_device_role_t rol = OThread.otGetDeviceRole();
  if (rol != rolAnterior) {                 // cambios de papel
    Serial.printf("Cambio de rol: %s\n",
                  OThread.otGetStringDeviceRole());
    OThread.clearAllAddressCache();         // las RLOC cambian
    rolAnterior = rol;
    informe();
  }
  int n = udp.parsePacket();                // ¿datagrama en cola?
  if (n > 0) {
    char texto[128];
    int leidos = udp.read(texto, sizeof(texto) - 1);
    texto[leidos > 0 ? leidos : 0] = '\0';
    Serial.printf("UDP de [%s]:%u -> %s\n",
                  udp.remoteIP().toString().c_str(),
                  udp.remotePort(), texto);
  }
  if (millis() - ultimoInforme >= INFORME_MS) {
    ultimoInforme = millis();
    informe();
  }
  delay(10);   // cede la CPU; la pila corre en su propia tarea
}
