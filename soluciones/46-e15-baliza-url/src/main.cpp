// Capítulo 46, ejercicio 15 — La baliza 46c con una cuarta trama,
// Eddystone-URL con https://www.espressif.com/ comprimida:
//   0x01 = «https://www.», «espressif» en ASCII, 0x00 = «.com/».
// Alterna iBeacon, Eddystone-UID, Eddystone-TLM y Eddystone-URL.
// Los bytes se escriben a mano para que se vean igual que en el
// texto y en el decodificador del PC (python/ble/balizas.py).
// La baliza no admite conexiones: anuncio «no conectable».
#include <Arduino.h>
#include <NimBLEDevice.h>

// Potencia medida a 1 m (iBeacon) y a 0 m (Eddystone), en dBm.
// Son valores de calibración: mídelos con tu placa (capítulo 46).
constexpr int8_t RSSI_1M = -59;
constexpr int8_t RSSI_0M = -18;
constexpr uint32_t PERIODO_MS = 1000;

// UUID de la baliza (iBeacon) y espacio de nombres (Eddystone).
const uint8_t UUID_BALIZA[16] = {
    0xe0, 0xe5, 0x00, 0x46, 0x34, 0x78, 0x44, 0xb5,
    0xbd, 0xd8, 0x45, 0x04, 0xc7, 0x5d, 0xd6, 0x6f};

uint32_t ultimo = 0, anuncios = 0;
uint8_t turno = 0;

void anunciar(const NimBLEAdvertisementData& datos) {
  NimBLEAdvertising* a = NimBLEDevice::getAdvertising();
  a->stop();
  a->setAdvertisementData(datos);
  a->start();
}

void tramaIBeacon() {
  std::vector<uint8_t> m = {0x4C, 0x00, 0x02, 0x15};  // Apple, iBeacon
  m.insert(m.end(), UUID_BALIZA, UUID_BALIZA + 16);
  const uint16_t mayor = 1, menor = 46;               // big-endian
  m.push_back(mayor >> 8); m.push_back(mayor & 0xFF);
  m.push_back(menor >> 8); m.push_back(menor & 0xFF);
  m.push_back(uint8_t(RSSI_1M));
  NimBLEAdvertisementData d;
  d.setFlags(BLE_HS_ADV_F_DISC_GEN | BLE_HS_ADV_F_BREDR_UNSUP);
  d.setManufacturerData(m);
  anunciar(d);
}

void tramaEddystone(const std::vector<uint8_t>& trama) {
  NimBLEAdvertisementData d;
  d.setFlags(BLE_HS_ADV_F_DISC_GEN | BLE_HS_ADV_F_BREDR_UNSUP);
  d.setCompleteServices16({NimBLEUUID(uint16_t(0xFEAA))});
  d.setServiceData(NimBLEUUID(uint16_t(0xFEAA)), trama);
  anunciar(d);
}

void tramaUid() {
  // 0x00, potencia a 0 m, espacio de nombres (10 B), instancia (6 B),
  // dos bytes reservados a cero.
  std::vector<uint8_t> t = {0x00, uint8_t(RSSI_0M)};
  t.insert(t.end(), UUID_BALIZA, UUID_BALIZA + 10);
  const uint8_t instancia[6] = {0, 0, 0, 0, 0x00, 0x46};
  t.insert(t.end(), instancia, instancia + 6);
  t.push_back(0); t.push_back(0);
  tramaEddystone(t);
}

void tramaTlm() {
  // 0x20, versión 0, mV (u16), temperatura 8.8 con signo, contador de
  // anuncios (u32) y décimas de segundo desde el arranque (u32).
  const uint16_t mv = 3300;  // sin medidor de pila: valor fijo
  const float t = temperatureRead();
  const int16_t t88 = isnan(t) ? int16_t(0x8000) : int16_t(t * 256);
  const uint32_t decimas = millis() / 100;
  std::vector<uint8_t> v = {0x20, 0x00, uint8_t(mv >> 8),
                            uint8_t(mv & 0xFF), uint8_t(t88 >> 8),
                            uint8_t(t88 & 0xFF)};
  for (int i = 3; i >= 0; i--) v.push_back(anuncios >> (8 * i));
  for (int i = 3; i >= 0; i--) v.push_back(decimas >> (8 * i));
  tramaEddystone(v);
}

void tramaUrl() {
  // 0x10, potencia a 0 m, esquema y URL comprimida (10 de 17 B).
  std::vector<uint8_t> u = {0x10, uint8_t(RSSI_0M), 0x01};
  const char texto[] = "espressif";
  u.insert(u.end(), texto, texto + sizeof texto - 1);
  u.push_back(0x00);  // «.com/»
  tramaEddystone(u);
}

void setup() {
  Serial.begin(115200);
  NimBLEDevice::init("");
  NimBLEAdvertising* a = NimBLEDevice::getAdvertising();
  a->setConnectableMode(BLE_GAP_CONN_MODE_NON);  // solo emite
  a->setMinInterval(160);  // 100 ms: unas 10 emisiones por trama
  a->setMaxInterval(160);
  Serial.printf("Baliza %s\n",
                NimBLEDevice::getAddress().toString().c_str());
}

void loop() {
  if (millis() - ultimo < PERIODO_MS) return;
  ultimo = millis();
  anuncios += PERIODO_MS / 100;  // aproximado: 10 por segundo
  switch (turno++ % 4) {
    case 0: tramaIBeacon(); Serial.println("iBeacon"); break;
    case 1: tramaUid(); Serial.println("Eddystone-UID"); break;
    case 2: tramaTlm(); Serial.println("Eddystone-TLM"); break;
    default: tramaUrl(); Serial.println("Eddystone-URL"); break;
  }
}
