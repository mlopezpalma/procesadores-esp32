// Capítulo 46h — Receptor BLE 5 para la prueba de alcance. Escanea
// los PHY 1M y Coded a la vez, se queda con los anuncios del emisor
// 46g y cada 10 s imprime una línea de resumen:
//   RESUMEN phy=<1|3> rssi_medio=<dBm> recibidas=<n> esperadas=<n>
// «esperadas» sale de los números de secuencia: si llegan la 100 y la
// 150, el emisor envió 51. La fracción recibida mide el enlace.
#include <Arduino.h>
#include <NimBLEDevice.h>

#if !CONFIG_BT_NIMBLE_EXT_ADV
#error "Falta -DMYNEWT_VAL_BLE_EXT_ADV=1 en build_flags"
#endif

constexpr uint32_t RESUMEN_MS = 10000;

// Lo comparten la tarea de NimBLE (escribe) y loop() (lee).
portMUX_TYPE cerrojo = portMUX_INITIALIZER_UNLOCKED;
uint32_t primera = 0, ultima = 0, recibidas = 0;
int32_t sumaRssi = 0;
uint8_t phyVisto = 0;
uint32_t secAnterior = UINT32_MAX;
uint32_t ultimoResumen = 0;

class AlEscanear : public NimBLEScanCallbacks {
  void onResult(const NimBLEAdvertisedDevice* d) override {
    const std::string m = d->getManufacturerData();
    if (m.size() < 11 || m[0] != char(0xE5) || m[1] != 0x02 ||
        m.compare(2, 3, "F46") != 0) {
      return;  // no es el emisor del libro
    }
    uint32_t sec;
    memcpy(&sec, m.data() + 7, 4);
    if (sec == secAnterior) return;  // la misma secuencia repetida
    portENTER_CRITICAL(&cerrojo);
    secAnterior = sec;
    if (recibidas == 0) primera = sec;
    ultima = sec;
    recibidas++;
    sumaRssi += d->getRSSI();
    phyVisto = d->getPrimaryPhy();
    portEXIT_CRITICAL(&cerrojo);
  }
} alEscanear;

void setup() {
  Serial.begin(115200);
  delay(1500);
  NimBLEDevice::init("");
  NimBLEScan* e = NimBLEDevice::getScan();
  e->setScanCallbacks(&alEscanear, true);
  e->setPhy(NimBLEScan::Phy::SCAN_ALL);  // 1M y Coded
  e->setActiveScan(false);
  e->setInterval(100);
  e->setWindow(100);
  e->setMaxResults(0);
  e->start(0, false, true);
  Serial.println("Esperando al emisor 46g...");
}

void loop() {
  if (millis() - ultimoResumen < RESUMEN_MS) return;
  ultimoResumen = millis();
  portENTER_CRITICAL(&cerrojo);
  const uint32_t n = recibidas;
  const uint32_t esp = n ? ultima - primera + 1 : 0;
  const int32_t suma = sumaRssi;
  const uint8_t p = phyVisto;
  recibidas = 0;
  sumaRssi = 0;
  portEXIT_CRITICAL(&cerrojo);
  Serial.printf("RESUMEN phy=%u rssi_medio=%.1f recibidas=%lu "
                "esperadas=%lu\n",
                p, n ? float(suma) / n : 0.0f, (unsigned long)n,
                (unsigned long)esp);
}
