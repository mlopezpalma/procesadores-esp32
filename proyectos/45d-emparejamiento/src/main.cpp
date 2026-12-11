// Capítulo 45d — Emparejamiento con passkey y vinculación (bonding).
// El ESP32 se declara «solo pantalla» (aquí la pantalla es el monitor
// serie): muestra un número de 6 cifras que hay que teclear en el
// móvil. Una característica solo se puede leer con el enlace cifrado
// y autenticado; si no, el ESP32 contesta «autenticación
// insuficiente» y el móvil lanza el emparejamiento.
// Órdenes: 'b' cuenta los vínculos guardados; 'x' los borra todos.
#include <Arduino.h>
#include <NimBLEDevice.h>

#define UUID_SERVICIO "e0e50011-3478-44b5-bdd8-4504c75dd66f"
#define UUID_SECRETO  "e0e50012-3478-44b5-bdd8-4504c75dd66f"

constexpr char NOMBRE[] = "Fabrica-45d";

// Passkey nueva en cada arranque: 000000-999999 con el RNG del chip.
uint32_t passkey = 0;

class AlConectar : public NimBLEServerCallbacks {
  void onConnect(NimBLEServer* s, NimBLEConnInfo& info) override {
    Serial.printf("Conectado %s (cifrado: %s)\n",
                  info.getAddress().toString().c_str(),
                  info.isEncrypted() ? "sí" : "no");
  }
  void onDisconnect(NimBLEServer* s, NimBLEConnInfo& info,
                    int motivo) override {
    Serial.printf("Desconectado (0x%02x)\n", motivo & 0xFF);
    NimBLEDevice::startAdvertising();
  }
  uint32_t onPassKeyDisplay() override {
    Serial.printf(">>> Teclea en el móvil: %06lu <<<\n",
                  (unsigned long)passkey);
    return passkey;
  }
  void onAuthenticationComplete(NimBLEConnInfo& info) override {
    Serial.printf("Seguridad: cifrado %s, autenticado %s, "
                  "vinculado %s, clave de %u bytes\n",
                  info.isEncrypted() ? "sí" : "no",
                  info.isAuthenticated() ? "sí" : "no",
                  info.isBonded() ? "sí" : "no", info.getSecKeySize());
    if (!info.isAuthenticated()) {
      Serial.println("Sin MITM: desconecto");
      NimBLEDevice::getServer()->disconnect(info.getConnHandle());
    }
  }
} alConectar;

void setup() {
  Serial.begin(115200);
  delay(1500);
  passkey = esp_random() % 1000000;
  NimBLEDevice::init(NOMBRE);
  // bonding = guardar las claves en NVS; mitm = exigir passkey;
  // sc = LE Secure Connections (ECDH P-256) en vez de «legacy».
  NimBLEDevice::setSecurityAuth(true, true, true);
  NimBLEDevice::setSecurityIOCap(BLE_HS_IO_DISPLAY_ONLY);

  NimBLEServer* servidor = NimBLEDevice::createServer();
  servidor->setCallbacks(&alConectar);
  NimBLEService* serv = servidor->createService(UUID_SERVICIO);
  NimBLECharacteristic* secreto = serv->createCharacteristic(
      UUID_SECRETO, NIMBLE_PROPERTY::READ | NIMBLE_PROPERTY::READ_ENC |
                        NIMBLE_PROPERTY::READ_AUTHEN);
  secreto->setValue("Solo con passkey");

  NimBLEAdvertising* anuncio = NimBLEDevice::getAdvertising();
  anuncio->setName(NOMBRE);
  anuncio->start();
  Serial.printf("Anunciando %s; vínculos guardados: %d\n", NOMBRE,
                NimBLEDevice::getNumBonds());
}

void loop() {
  if (!Serial.available()) return;
  const char c = Serial.read();
  if (c == 'b') {
    Serial.printf("Vínculos guardados: %d\n",
                  NimBLEDevice::getNumBonds());
  } else if (c == 'x') {
    NimBLEDevice::deleteAllBonds();
    Serial.println("Vínculos borrados (bórralo también en el móvil)");
  }
}
