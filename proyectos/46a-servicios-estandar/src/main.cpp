// Capítulo 46a — Servicios estándar del Bluetooth SIG: Battery,
// Heart Rate y Environmental Sensing. Con UUID de 16 bits y formatos
// de la especificación, cualquier aplicación (nRF Connect, nRF
// Toolbox, relojes deportivos) los entiende sin código propio.
// Los valores son sintéticos (salvo la temperatura del chip): el
// objetivo es el formato, no el sensor.
#include <Arduino.h>
#include <NimBLEDevice.h>

// UUID de 16 bits del SIG (el literal suelto sería ambiguo).
inline NimBLEUUID uuid16(uint16_t v) { return NimBLEUUID(v); }

constexpr char NOMBRE[] = "Fabrica-46a";
constexpr uint32_t PERIODO_MS = 1000;

NimBLECharacteristic *carBateria, *carPulso, *carTemp, *carHumedad;
uint32_t ultimo = 0;
uint8_t bateria = 100;  // %
float fase = 0;         // para un pulso que sube y baja

// Heart Rate Measurement (0x2A37): byte de flags y campos que dicen
// esos flags. Aquí: bit 0 = 0 (pulso en uint8), bits 1-2 = 11
// (contacto con la piel detectado), bit 4 = 1 (hay intervalo RR).
void notificarPulso(uint8_t ppm) {
  // Intervalo RR en unidades de 1/1024 s.
  const uint16_t rr = uint16_t(lroundf(60.0f / ppm * 1024));
  const uint8_t trama[4] = {0x16, ppm, uint8_t(rr & 0xFF),
                            uint8_t(rr >> 8)};
  carPulso->setValue(trama, sizeof trama);
  carPulso->notify();
}

void setup() {
  Serial.begin(115200);
  NimBLEDevice::init(NOMBRE);
  NimBLEServer* servidor = NimBLEDevice::createServer();
  servidor->advertiseOnDisconnect(true);  // vuelve a anunciar solo

  // Battery Service 0x180F: Battery Level 0x2A19, uint8 en %.
  NimBLEService* sBat = servidor->createService(uuid16(0x180F));
  carBateria = sBat->createCharacteristic(
      uuid16(0x2A19),
      NIMBLE_PROPERTY::READ | NIMBLE_PROPERTY::NOTIFY);
  carBateria->setValue(bateria);

  // Heart Rate Service 0x180D: medida 0x2A37 (solo notifica) y
  // posición del sensor 0x2A38 (1 = pecho).
  NimBLEService* sHr = servidor->createService(uuid16(0x180D));
  carPulso = sHr->createCharacteristic(uuid16(0x2A37),
                                       NIMBLE_PROPERTY::NOTIFY);
  sHr->createCharacteristic(uuid16(0x2A38), NIMBLE_PROPERTY::READ)
      ->setValue(uint8_t(1));

  // Environmental Sensing 0x181A: Temperature 0x2A6E (sint16,
  // 0,01 °C) y Humidity 0x2A6F (uint16, 0,01 %).
  NimBLEService* sEss = servidor->createService(uuid16(0x181A));
  carTemp = sEss->createCharacteristic(
      uuid16(0x2A6E),
      NIMBLE_PROPERTY::READ | NIMBLE_PROPERTY::NOTIFY);
  carHumedad = sEss->createCharacteristic(
      uuid16(0x2A6F),
      NIMBLE_PROPERTY::READ | NIMBLE_PROPERTY::NOTIFY);

  // Anuncio: flags + lista de UUID de 16 bits (3 x 2 B) + nombre.
  NimBLEAdvertising* anuncio = NimBLEDevice::getAdvertising();
  anuncio->addServiceUUID(sHr->getUUID());
  anuncio->addServiceUUID(sBat->getUUID());
  anuncio->addServiceUUID(sEss->getUUID());
  anuncio->setName(NOMBRE);
  anuncio->start();
  Serial.printf("%s anunciando 0x180D, 0x180F y 0x181A\n", NOMBRE);
}

void loop() {
  if (millis() - ultimo < PERIODO_MS) return;
  ultimo = millis();
  fase += 0.1f;
  const uint8_t ppm = uint8_t(70 + 15 * sinf(fase));
  const float t = temperatureRead();
  const int16_t temp =
      isnan(t) ? INT16_MIN : int16_t(lroundf(t * 100));
  const uint16_t hum = uint16_t(4500 + 500 * sinf(fase / 3));
  if (ultimo % 60000 < PERIODO_MS && bateria > 0) bateria--;

  carTemp->setValue(temp);
  carHumedad->setValue(hum);
  carBateria->setValue(bateria);
  if (NimBLEDevice::getServer()->getConnectedCount() > 0) {
    notificarPulso(ppm);
    carTemp->notify();
    carHumedad->notify();
    carBateria->notify();
  }
  Serial.printf("pulso %u ppm, T %.2f °C, HR %.2f %%, batería %u %%\n",
                ppm, temp / 100.0f, hum / 100.0f, bateria);
}
