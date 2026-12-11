// Capítulo 45, ejercicio 14 — El central 45c ampliado: además de
// cambiar el LED de 45b cada 5 s, cada pulsación del botón BOOT
// cambia el relé de 45b (escritura con respuesta). Antirrebote con
// millis(): se ignoran pulsaciones a menos de 300 ms de la anterior.
#include <Arduino.h>
#include <NimBLEDevice.h>

#define UUID_SERVICIO "e0e50001-3478-44b5-bdd8-4504c75dd66f"
#define UUID_TEMP     "e0e50002-3478-44b5-bdd8-4504c75dd66f"
#define UUID_LED      "e0e50003-3478-44b5-bdd8-4504c75dd66f"
#define UUID_RELE     "e0e50004-3478-44b5-bdd8-4504c75dd66f"

#if CONFIG_IDF_TARGET_ESP32 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_BOOT = 0;
#else
constexpr int PIN_BOOT = 9;  // C3, C6 y H2
#endif
constexpr uint32_t ANTIRREBOTE_MS = 300;

constexpr uint32_t ESCANEO_MS = 10000;  // cada intento de búsqueda
constexpr uint32_t PERIODO_LED_MS = 5000;

const NimBLEAdvertisedDevice* objetivo = nullptr;
NimBLEClient* cliente = nullptr;
NimBLERemoteCharacteristic* carLed = nullptr;
NimBLERemoteCharacteristic* carRele = nullptr;
uint8_t estadoRele = 0;
uint32_t ultimaPulsacion = 0;
bool botonAntes = false;
volatile bool hayQueConectar = false;
uint32_t ultimoLed = 0;
uint8_t estadoLed = 0;

class AlEscanear : public NimBLEScanCallbacks {
  void onResult(const NimBLEAdvertisedDevice* d) override {
    if (!d->isAdvertisingService(NimBLEUUID(UUID_SERVICIO))) return;
    Serial.printf("Encontrado %s, RSSI %d dBm\n",
                  d->getAddress().toString().c_str(), d->getRSSI());
    NimBLEDevice::getScan()->stop();
    objetivo = d;
    hayQueConectar = true;  // se conecta en loop(), no aquí
  }
  void onScanEnd(const NimBLEScanResults&, int) override {
    if (!hayQueConectar) {
      NimBLEDevice::getScan()->start(ESCANEO_MS, false, true);
    }
  }
} alEscanear;

class AlConectar : public NimBLEClientCallbacks {
  void onConnect(NimBLEClient* c) override {
    Serial.println("Conectado");
  }
  void onDisconnect(NimBLEClient* c, int motivo) override {
    Serial.printf("Desconectado (0x%02x); vuelvo a buscar\n",
                  motivo & 0xFF);
    carLed = nullptr;
    carRele = nullptr;
    NimBLEDevice::getScan()->start(ESCANEO_MS, false, true);
  }
} alConectar;

// Se llama en la tarea de NimBLE: corto y sin esperas.
void alNotificar(NimBLERemoteCharacteristic* c, uint8_t* datos,
                 size_t n, bool esNotificacion) {
  if (n != 2) return;
  const int16_t centesimas = int16_t(datos[0] | (datos[1] << 8));
  Serial.printf("Notificación: %.2f °C\n", centesimas / 100.0f);
}

bool conectar() {
  if (cliente == nullptr) {
    cliente = NimBLEDevice::createClient();
    cliente->setClientCallbacks(&alConectar, false);
    // Intervalo 15-30 ms (12-24 x 1,25), latencia 0, 4 s.
    cliente->setConnectionParams(12, 24, 0, 400);
    cliente->setConnectTimeout(5000);
  }
  if (!cliente->connect(objetivo)) return false;

  NimBLERemoteService* serv = cliente->getService(UUID_SERVICIO);
  if (serv == nullptr) return false;
  NimBLERemoteCharacteristic* temp = serv->getCharacteristic(UUID_TEMP);
  carLed = serv->getCharacteristic(UUID_LED);
  carRele = serv->getCharacteristic(UUID_RELE);
  if (!temp || !carLed || !carRele) return false;

  const NimBLEAttValue v = temp->readValue();  // lectura explícita
  if (v.size() == 2) {
    Serial.printf("Lectura: %.2f °C\n",
                  int16_t(v[0] | (v[1] << 8)) / 100.0f);
  }
  // subscribe(true) escribe 0x0001 en el CCCD de la característica.
  return temp->subscribe(true, alNotificar);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_BOOT, INPUT_PULLUP);
  delay(1500);
  NimBLEDevice::init("Fabrica-45c");
  NimBLEScan* escaner = NimBLEDevice::getScan();
  escaner->setScanCallbacks(&alEscanear, false);
  escaner->setActiveScan(true);
  escaner->setInterval(100);
  escaner->setWindow(100);  // ventana = intervalo: escucha siempre
  escaner->start(ESCANEO_MS, false, true);
  Serial.println("Buscando el servicio de 45b...");
}

void loop() {
  if (hayQueConectar) {
    hayQueConectar = false;
    if (!conectar()) {
      Serial.println("Fallo al conectar; vuelvo a buscar");
      if (cliente && cliente->isConnected()) cliente->disconnect();
      NimBLEDevice::getScan()->start(ESCANEO_MS, false, true);
    }
  }
  if (carLed && cliente && cliente->isConnected() &&
      millis() - ultimoLed >= PERIODO_LED_MS) {
    ultimoLed = millis();
    estadoLed ^= 1;
    // true = escritura con respuesta: el periférico confirma.
    const bool ok = carLed->writeValue(&estadoLed, 1, true);
    Serial.printf("LED <- %u (%s)\n", estadoLed, ok ? "ok" : "fallo");
  }
  // Flanco de bajada de BOOT (pulsado = LOW) con antirrebote.
  const bool boton = digitalRead(PIN_BOOT) == LOW;
  if (boton && !botonAntes &&
      millis() - ultimaPulsacion >= ANTIRREBOTE_MS) {
    ultimaPulsacion = millis();
    if (carRele && cliente && cliente->isConnected()) {
      estadoRele ^= 1;
      const bool ok = carRele->writeValue(&estadoRele, 1, true);
      Serial.printf("Relé <- %u (%s)\n", estadoRele,
                    ok ? "ok" : "fallo");
    }
  }
  botonAntes = boton;
}
