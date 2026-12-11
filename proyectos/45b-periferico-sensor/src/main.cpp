// Capítulo 45b — Periférico BLE: un sensor que notifica, un LED y un
// relé que se mandan desde el móvil (nRF Connect o LightBlue), desde
// Python (bleak) o desde el navegador (Web Bluetooth).
// Servicio propio de 128 bits con tres características:
//   ...0002 temperatura  LEER | NOTIFICAR  int16 LE, centésimas de °C
//   ...0003 LED          LEER | ESCRIBIR   uint8: 0 apaga, 1 enciende
//   ...0004 relé         LEER | ESCRIBIR   uint8, igual que el LED
// La temperatura es la del sensor interno del chip (no la del aire).
#include <Arduino.h>
#include <NimBLEDevice.h>

#if CONFIG_IDF_TARGET_ESP32 || CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_LED = 18;   // LED con 330 ohm a GND
constexpr int PIN_RELE = 19;  // entrada del módulo de relé
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_LED = 10;
constexpr int PIN_RELE = 11;
#else  // ESP32-S3 y ESP32-C3
constexpr int PIN_LED = 4;
constexpr int PIN_RELE = 5;
#endif

// UUID propios: una base aleatoria, generada una vez, en la que solo
// cambia el primer grupo (0001 servicio, 0002-0004 características).
#define UUID_SERVICIO "e0e50001-3478-44b5-bdd8-4504c75dd66f"
#define UUID_TEMP     "e0e50002-3478-44b5-bdd8-4504c75dd66f"
#define UUID_LED      "e0e50003-3478-44b5-bdd8-4504c75dd66f"
#define UUID_RELE     "e0e50004-3478-44b5-bdd8-4504c75dd66f"

constexpr uint32_t PERIODO_MS = 1000;  // una notificación por segundo
constexpr char NOMBRE[] = "Fabrica-45b";

NimBLECharacteristic* carTemp = nullptr;
uint32_t ultimo = 0;

class AlConectar : public NimBLEServerCallbacks {
  void onConnect(NimBLEServer* s, NimBLEConnInfo& info) override {
    Serial.printf("Conectado %s: intervalo %.2f ms, latencia %u, "
                  "timeout %u ms\n",
                  info.getAddress().toString().c_str(),
                  info.getConnInterval() * 1.25f,
                  info.getConnLatency(),
                  info.getConnTimeout() * 10u);
    // Pide 30-50 ms, latencia 0 y 4 s de supervisión (unidades
    // de 1,25 ms y de 10 ms). El central decide si lo acepta.
    s->updateConnParams(info.getConnHandle(), 24, 40, 0, 400);
  }
  void onDisconnect(NimBLEServer* s, NimBLEConnInfo& info,
                    int motivo) override {
    Serial.printf("Desconectado, motivo 0x%02x; vuelvo a anunciar\n",
                  motivo & 0xFF);
    NimBLEDevice::startAdvertising();
  }
  void onMTUChange(uint16_t mtu, NimBLEConnInfo& info) override {
    Serial.printf("MTU acordada: %u bytes\n", mtu);
  }
  void onConnParamsUpdate(NimBLEConnInfo& info) override {
    Serial.printf("Nuevos parámetros: %.2f ms, latencia %u\n",
                  info.getConnInterval() * 1.25f,
                  info.getConnLatency());
  }
} alConectar;

// Una sola clase para el LED y el relé: el pin va en el constructor.
class AlEscribirSalida : public NimBLECharacteristicCallbacks {
 public:
  explicit AlEscribirSalida(int pin) : pin_(pin) {}
  void onWrite(NimBLECharacteristic* c, NimBLEConnInfo& i) override {
    const NimBLEAttValue v = c->getValue();
    if (v.size() != 1 || v[0] > 1) {
      Serial.println("Escritura rechazada: se espera 00 o 01");
      return;
    }
    digitalWrite(pin_, v[0] ? HIGH : LOW);
    Serial.printf("GPIO %d <- %u\n", pin_, v[0]);
  }

 private:
  int pin_;
};
AlEscribirSalida alEscribirLed(PIN_LED), alEscribirRele(PIN_RELE);

class AlSuscribir : public NimBLECharacteristicCallbacks {
  void onSubscribe(NimBLECharacteristic* c, NimBLEConnInfo& i,
                   uint16_t valor) override {
    // valor = contenido del CCCD: 1 notificar, 2 indicar, 0 nada.
    Serial.printf("CCCD de temperatura = %u\n", valor);
  }
} alSuscribir;

// Temperatura del chip en centésimas de grado, como int16.
int16_t leerCentesimas() {
  const float t = temperatureRead();
  if (isnan(t)) return INT16_MIN;  // sin sensor: valor «no válido»
  return int16_t(lroundf(t * 100.0f));
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_RELE, OUTPUT);
  NimBLEDevice::init(NOMBRE);
  NimBLEDevice::setMTU(247);  // propone 247; el otro extremo decide

  NimBLEServer* servidor = NimBLEDevice::createServer();
  servidor->setCallbacks(&alConectar);
  NimBLEService* serv = servidor->createService(UUID_SERVICIO);

  carTemp = serv->createCharacteristic(
      UUID_TEMP, NIMBLE_PROPERTY::READ | NIMBLE_PROPERTY::NOTIFY);
  carTemp->setCallbacks(&alSuscribir);
  carTemp->createDescriptor("2901", NIMBLE_PROPERTY::READ, 20)
      ->setValue("Temperatura chip");

  NimBLECharacteristic* led = serv->createCharacteristic(
      UUID_LED, NIMBLE_PROPERTY::READ | NIMBLE_PROPERTY::WRITE);
  led->setCallbacks(&alEscribirLed);
  led->setValue(uint8_t(0));

  NimBLECharacteristic* rele = serv->createCharacteristic(
      UUID_RELE, NIMBLE_PROPERTY::READ | NIMBLE_PROPERTY::WRITE);
  rele->setCallbacks(&alEscribirRele);
  rele->setValue(uint8_t(0));

  // Anuncio: flags (3 B) + UUID de 128 bits (18 B) = 21 de 31 B.
  // El nombre (2 + 11 B) ya no cabe: va en la respuesta al escaneo.
  NimBLEAdvertisementData datosAnuncio, datosRespuesta;
  datosAnuncio.setFlags(BLE_HS_ADV_F_DISC_GEN |
                        BLE_HS_ADV_F_BREDR_UNSUP);
  datosAnuncio.setCompleteServices(NimBLEUUID(UUID_SERVICIO));
  datosRespuesta.setName(NOMBRE);
  NimBLEAdvertising* anuncio = NimBLEDevice::getAdvertising();
  anuncio->enableScanResponse(true);  // antes de fijar los datos
  anuncio->setAdvertisementData(datosAnuncio);
  anuncio->setScanResponseData(datosRespuesta);
  anuncio->setMinInterval(160);  // 160 x 0,625 ms = 100 ms
  anuncio->setMaxInterval(240);  // 240 x 0,625 ms = 150 ms
  anuncio->start();
  Serial.printf("Anunciando como %s desde %s\n", NOMBRE,
                NimBLEDevice::getAddress().toString().c_str());
}

void loop() {
  if (millis() - ultimo < PERIODO_MS) return;
  ultimo = millis();
  const int16_t centesimas = leerCentesimas();
  carTemp->setValue(centesimas);  // 2 bytes, little-endian
  if (NimBLEDevice::getServer()->getConnectedCount() > 0) {
    carTemp->notify();  // solo llega a quien activó el CCCD
  }
  Serial.printf("T = %.2f °C\n", centesimas / 100.0f);
}
