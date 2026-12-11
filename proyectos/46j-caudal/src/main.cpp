// Capítulo 46j — Caudal BLE: el periférico envía notificaciones tan
// rápido como puede. Al conectarse pide intervalo corto, paquetes
// largos (DLE, 251 B) y, si el chip es BLE 5, PHY de 2 Mbit/s. El
// cliente del PC (python -m ble caudal) mide los bytes que recibe.
// Cada segundo imprime los bytes útiles enviados (sin cabeceras).
#include <Arduino.h>
#include <NimBLEDevice.h>

#define UUID_SERVICIO "e0e50001-3478-44b5-bdd8-4504c75dd66f"
#define UUID_CAUDAL   "e0e50005-3478-44b5-bdd8-4504c75dd66f"

NimBLECharacteristic* carCaudal = nullptr;
volatile bool suscrito = false;
volatile uint16_t mtu = 23;
uint32_t enviados = 0, ultimo = 0, numero = 0;

class AlConectar : public NimBLEServerCallbacks {
  void onConnect(NimBLEServer* s, NimBLEConnInfo& i) override {
    const uint16_t h = i.getConnHandle();
    s->updateConnParams(h, 6, 12, 0, 400);  // 7,5-15 ms
    s->setDataLen(h, 251);                   // DLE: PDU de 251 B
#if !CONFIG_IDF_TARGET_ESP32
    s->updatePhy(h, BLE_GAP_LE_PHY_2M_MASK, BLE_GAP_LE_PHY_2M_MASK, 0);
#endif
  }
  void onDisconnect(NimBLEServer*, NimBLEConnInfo&, int) override {
    suscrito = false;
    NimBLEDevice::startAdvertising();
  }
  void onMTUChange(uint16_t m, NimBLEConnInfo&) override {
    mtu = m;
    Serial.printf("MTU %u: %u B útiles por notificación\n", m, m - 3);
  }
  void onConnParamsUpdate(NimBLEConnInfo& i) override {
    Serial.printf("Intervalo %.2f ms\n", i.getConnInterval() * 1.25f);
  }
  void onPhyUpdate(NimBLEConnInfo&, uint8_t tx, uint8_t rx) override {
    Serial.printf("PHY tx=%u rx=%u (1 = 1M, 2 = 2M)\n", tx, rx);
  }
} alConectar;

class AlSuscribir : public NimBLECharacteristicCallbacks {
  void onSubscribe(NimBLECharacteristic*, NimBLEConnInfo&,
                   uint16_t v) override {
    suscrito = (v & 1) != 0;
  }
} alSuscribir;

void setup() {
  Serial.begin(115200);
  NimBLEDevice::init("Fabrica-46j");
  NimBLEDevice::setMTU(247);  // 247 - 3 = 244 B: cabe en una PDU
  NimBLEServer* servidor = NimBLEDevice::createServer();
  servidor->setCallbacks(&alConectar);
  NimBLEService* serv = servidor->createService(UUID_SERVICIO);
  carCaudal = serv->createCharacteristic(UUID_CAUDAL,
                                         NIMBLE_PROPERTY::NOTIFY);
  carCaudal->setCallbacks(&alSuscribir);
  NimBLEAdvertising* a = NimBLEDevice::getAdvertising();
  a->addServiceUUID(UUID_SERVICIO);
  a->enableScanResponse(true);
  a->setName("Fabrica-46j");
  a->start();
}

void loop() {
  if (suscrito) {
    uint8_t bloque[244];
    const uint16_t n = min<uint16_t>(mtu - 3, sizeof bloque);
    memcpy(bloque, &numero, 4);  // número de bloque: detecta pérdidas
    if (carCaudal->notify(bloque, n)) {
      numero++;
      enviados += n;
    } else {
      delay(1);  // colas llenas: espera a que la radio las vacíe
    }
  }
  if (millis() - ultimo >= 1000) {
    ultimo = millis();
    if (enviados) {
      Serial.printf("%.1f kbit/s útiles\n", enviados * 8 / 1000.0f);
    }
    enviados = 0;
  }
}
