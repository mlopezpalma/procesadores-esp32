// Mando por Web Bluetooth (NimBLE-Arduino 2.6.0). Un servicio propio
// con dos características:
//   ...0002 orden   ESCRIBIR (con y sin respuesta), 3 bytes:
//           tipo (0 mando, 1 parar, 2 manual, 3 automático, 4 rearmar),
//           v en cm/s (int8) y w en 0,05 rad/s (int8)
//   ...0003 estado  LEER | NOTIFICAR, 8 bytes, little endian:
//           estado, motivo, v en mm/s (int16), distancia del láser en
//           mm (uint16, 65535 = nada) y batería en mV (uint16)
// El mismo formato que web/robot/protocolo.js y robot/protocolo_ble.py.
#include <NimBLEDevice.h>
#include "compartido.h"

#define UUID_SERVICIO "7a740001-5c1e-4b8a-9d3f-2e6b0c4a8f15"
#define UUID_ORDEN    "7a740002-5c1e-4b8a-9d3f-2e6b0c4a8f15"
#define UUID_ESTADO   "7a740003-5c1e-4b8a-9d3f-2e6b0c4a8f15"

static NimBLECharacteristic* carEstado = nullptr;

class AlEscribirOrden : public NimBLECharacteristicCallbacks {
  void onWrite(NimBLECharacteristic* c, NimBLEConnInfo&) override {
    const NimBLEAttValue d = c->getValue();
    if (d.size() != 3 || d[0] > 4) return;      // formato desconocido
    const int32_t ahora = millis();
    conCerrojo([&] {
      if (d[0] == 0) {                          // joystick
        comp.vMando = int8_t(d[1]) * 0.01f;     // m/s
        comp.wMando = int8_t(d[2]) * 0.05f;     // rad/s
        comp.tMando = ahora;
      } else {
        comp.orden = robot::Orden(d[0]);        // 1..4 = PARAR..REARMAR
      }
    });
  }
} alEscribirOrden;

class AlDesconectar : public NimBLEServerCallbacks {
  void onDisconnect(NimBLEServer*, NimBLEConnInfo&, int) override {
    conCerrojo([] { comp.vMando = comp.wMando = 0; });
    NimBLEDevice::startAdvertising();          // que vuelva a verse
  }
} alDesconectar;

void iniciarMando() {
  NimBLEDevice::init("Robot-75a");
  NimBLEServer* servidor = NimBLEDevice::createServer();
  servidor->setCallbacks(&alDesconectar);
  NimBLEService* s = servidor->createService(UUID_SERVICIO);
  s->createCharacteristic(UUID_ORDEN, NIMBLE_PROPERTY::WRITE |
                                          NIMBLE_PROPERTY::WRITE_NR)
      ->setCallbacks(&alEscribirOrden);
  carEstado = s->createCharacteristic(
      UUID_ESTADO, NIMBLE_PROPERTY::READ | NIMBLE_PROPERTY::NOTIFY);
  NimBLEAdvertising* anuncio = NimBLEDevice::getAdvertising();
  anuncio->addServiceUUID(UUID_SERVICIO);
  anuncio->enableScanResponse(true);
  anuncio->setName("Robot-75a");
  anuncio->start();
}

void notificarMando(const Compartido& c) {
  if (!carEstado) return;
  const int16_t v = lroundf(c.v * 1000);
  const uint16_t d = isinf(c.dObst) ? 65535 : lroundf(c.dObst * 1000);
  const uint16_t mv =
      isnan(c.vBateria) ? 0 : lroundf(c.vBateria * 1000);
  const uint8_t b[8] = {c.estado, c.motivo, uint8_t(v), uint8_t(v >> 8),
                        uint8_t(d), uint8_t(d >> 8), uint8_t(mv),
                        uint8_t(mv >> 8)};
  carEstado->setValue(b, sizeof b);
  if (NimBLEDevice::getServer()->getConnectedCount() > 0)
    carEstado->notify();
}
