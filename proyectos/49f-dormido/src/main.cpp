// 49f — Dispositivo final dormido (SED) de la red Thread del libro.
// Se une como hijo con el receptor apagado en reposo (modo «-» de la
// CLI): no puede ser router y su padre le guarda los mensajes hasta
// que pregunta (data poll) cada PERIODO_SONDEO_MS. Cada minuto envía
// su temperatura por unicast al líder (49b), puerto 4949.
// OJO: el núcleo 3.3.13 precompilado no trae CONFIG_PM_ENABLE, así
// que aquí la radio duerme pero la CPU no entra en light sleep. El
// capítulo calcula las dos autonomías.
#include <Arduino.h>
#include "OThread.h"
#include "OThreadUDP.h"
#include <openthread/link.h>
#include <openthread/thread.h>
#include <esp_openthread_lock.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

constexpr uint16_t PUERTO_DATOS = 4949;
constexpr uint32_t PERIODO_ENVIO_MS = 60000;   // un dato por minuto
constexpr uint32_t PERIODO_SONDEO_MS = 5000;   // data poll al padre
constexpr uint32_t TIMEOUT_HIJO_S = 240;       // el padre lo olvida

OThreadUDP udp;
uint32_t ultimoEnvio = 0;
ot_device_role_t rolAnterior = OT_ROLE_DISABLED;

void configurarDormido() {
  otInstance *ot = OThread.getInstance();
  otLinkModeConfig modo = {};
  modo.mRxOnWhenIdle = false;   // receptor apagado en reposo
  modo.mDeviceType = false;     // MTD: no pide ser router
  modo.mNetworkData = false;    // solo datos de red estables
  esp_openthread_lock_acquire(portMAX_DELAY);  // la pila es de otra
  otThreadSetLinkMode(ot, modo);               // tarea: con cerrojo
  otLinkSetPollPeriod(ot, PERIODO_SONDEO_MS);
  otThreadSetChildTimeout(ot, TIMEOUT_HIJO_S);
  esp_openthread_lock_release();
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
  configurarDormido();          // antes de arrancar: se une ya dormido
  OThread.networkInterfaceUp();
  OThread.start();
}

void setup() {
  Serial.begin(115200);
  OThread.begin(false);
  unirse();
  udp.begin(PUERTO_DATOS);
  Serial.printf("49f: SED, sondeo cada %lu ms\n",
                (unsigned long)OThread.getPollPeriod());
}

void loop() {
  ot_device_role_t rol = OThread.otGetDeviceRole();
  if (rol != rolAnterior) {
    rolAnterior = rol;
    OThread.clearAllAddressCache();
    Serial.printf("Rol: %s RLOC16=0x%04x\n",
                  OThread.otGetStringDeviceRole(), OThread.getRloc16());
  }
  bool toca = ultimoEnvio == 0 ||
              millis() - ultimoEnvio >= PERIODO_ENVIO_MS;
  if (rol == OT_ROLE_CHILD && toca) {
    ultimoEnvio = millis();
    char texto[48];
    int n = snprintf(texto, sizeof(texto), "49f t=%.2f",
                     temperatureRead());
    udp.beginPacket(OThread.getLeaderRloc(), PUERTO_DATOS);
    udp.write((const uint8_t *)texto, n);
    Serial.printf("%s -> líder: %s\n", texto,
                  udp.endPacket() ? "ok" : "error");
  }
  delay(100);   // con PM activado aquí entraría en light sleep
}
