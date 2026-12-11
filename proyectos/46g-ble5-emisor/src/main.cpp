// Capítulo 46g — Emisor BLE 5: anuncio extendido no conectable con
// 100 bytes de datos de fabricante (no caben en un anuncio heredado
// de 31 B). Lleva un número de secuencia que cambia cada 200 ms; el
// receptor 46h cuenta cuántos le llegan para medir el alcance.
// Órdenes: '1' anuncio por PHY 1M, 'c' por Coded PHY (S=8), largo
// alcance; '+' y '-' suben o bajan la potencia de emisión.
#include <Arduino.h>
#include <NimBLEDevice.h>

#if !CONFIG_BT_NIMBLE_EXT_ADV
#error "Falta -DMYNEWT_VAL_BLE_EXT_ADV=1 en build_flags"
#endif

constexpr uint16_t ID_ESPRESSIF = 0x02E5;  // Company Identifier (SIG)
constexpr size_t BYTES_DATOS = 100;
constexpr uint32_t PERIODO_SEC_MS = 200;
constexpr uint32_t INTERVALO = 160;  // 160 x 0,625 ms = 100 ms

uint32_t secuencia = 0, ultimo = 0;
uint8_t phy = BLE_HCI_LE_PHY_1M;
int8_t potencia = 0;  // dBm

void publicar() {
  // Primario y secundario por el mismo PHY: 1M/1M o Coded/Coded.
  NimBLEExtAdvertisement anuncio(phy, phy);
  anuncio.setConnectable(false);
  anuncio.setScannable(false);
  anuncio.setMinInterval(INTERVALO);
  anuncio.setMaxInterval(INTERVALO);
  anuncio.setTxPower(potencia);
  std::vector<uint8_t> m(BYTES_DATOS, 0x00);
  m[0] = ID_ESPRESSIF & 0xFF;  // el Company ID va en little-endian
  m[1] = ID_ESPRESSIF >> 8;
  m[2] = 'F'; m[3] = '4'; m[4] = '6';  // marca del libro
  m[5] = phy;
  m[6] = uint8_t(potencia);
  memcpy(&m[7], &secuencia, 4);  // little-endian, como el ESP32
  anuncio.setManufacturerData(m);
  NimBLEExtAdvertising* a = NimBLEDevice::getAdvertising();
  a->setInstanceData(0, anuncio);
}

void arrancar() {
  NimBLEExtAdvertising* a = NimBLEDevice::getAdvertising();
  a->stop();
  publicar();
  if (!a->start(0)) Serial.println("No arranca el anuncio");
  Serial.printf("PHY %s, %d dBm\n",
                phy == BLE_HCI_LE_PHY_CODED ? "Coded S=8" : "1M",
                potencia);
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  NimBLEDevice::init("Fabrica-46g");
  arrancar();
}

void loop() {
  if (millis() - ultimo >= PERIODO_SEC_MS) {
    ultimo = millis();
    secuencia++;
    publicar();  // cambia los datos sin parar el anuncio
  }
  if (!Serial.available()) return;
  switch (Serial.read()) {
    case '1': phy = BLE_HCI_LE_PHY_1M; arrancar(); break;
    case 'c': phy = BLE_HCI_LE_PHY_CODED; arrancar(); break;
    case '+': potencia = min(potencia + 3, 18); arrancar(); break;
    case '-': potencia = max(potencia - 3, -24); arrancar(); break;
  }
}
