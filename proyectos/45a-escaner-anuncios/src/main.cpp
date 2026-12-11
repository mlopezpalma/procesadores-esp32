// Capítulo 45a — Escáner de anuncios BLE con NimBLE-Arduino 2.6.0.
// Escucha los canales 37, 38 y 39 y escribe una línea por anuncio:
//   ANUNCIO <dirección> <tipo> rssi=<dBm> datos=<hex> [nombre="..."]
// En escaneo activo, «datos» lleva el anuncio y detrás la respuesta.
// La línea la entiende el decodificador del PC:
//   python -m ble serie /dev/ttyUSB0
// Órdenes por el monitor serie: 'a' escaneo activo, 'p' pasivo.
#include <Arduino.h>
#include <NimBLEDevice.h>

constexpr uint32_t DURACION_MS = 0;    // 0 = escanear sin parar
constexpr uint16_t INTERVALO_MS = 100;  // cada cuánto cambia de canal
constexpr uint16_t VENTANA_MS = 50;     // cuánto escucha en cada uno
constexpr int RSSI_MINIMO = -90;       // por debajo, se ignora

// Convierte bytes en texto hexadecimal seguido, sin espacios.
String aHex(const uint8_t* p, size_t n) {
  static const char cifras[] = "0123456789abcdef";
  String s;
  s.reserve(2 * n);
  for (size_t i = 0; i < n; i++) {
    s += cifras[p[i] >> 4];
    s += cifras[p[i] & 0x0F];
  }
  return s;
}

class AlEscanear : public NimBLEScanCallbacks {
  void onResult(const NimBLEAdvertisedDevice* d) override {
    if (d->getRSSI() < RSSI_MINIMO) return;
    const std::vector<uint8_t>& datos = d->getPayload();
    Serial.printf("ANUNCIO %s %s rssi=%d datos=%s",
                  d->getAddress().toString().c_str(),
                  d->isConnectable() ? "conectable" : "no-conectable",
                  d->getRSSI(),
                  aHex(datos.data(), datos.size()).c_str());
    if (d->haveName()) {
      Serial.printf(" nombre=\"%s\"", d->getName().c_str());
    }
    Serial.println();
  }
  void onScanEnd(const NimBLEScanResults& r, int motivo) override {
    Serial.printf("# fin de escaneo: %d dispositivos, motivo %d\n",
                  r.getCount(), motivo);
  }
} alEscanear;

void empezar(bool activo) {
  NimBLEScan* escaner = NimBLEDevice::getScan();
  escaner->stop();
  escaner->setActiveScan(activo);  // activo: pide la respuesta
  escaner->start(DURACION_MS, false, true);
  Serial.printf("# escaneo %s, intervalo %u ms, ventana %u ms\n",
                activo ? "activo" : "pasivo", INTERVALO_MS,
                VENTANA_MS);
}

void setup() {
  Serial.begin(115200);
  delay(1500);  // tiempo para abrir el monitor (USB nativo)
  NimBLEDevice::init("");
  NimBLEScan* escaner = NimBLEDevice::getScan();
  escaner->setScanCallbacks(&alEscanear, true);  // true: duplicados
  escaner->setInterval(INTERVALO_MS);
  escaner->setWindow(VENTANA_MS);
  escaner->setMaxResults(0);  // no guarda resultados: ahorra RAM
  empezar(true);
}

void loop() {
  if (Serial.available()) {
    const char c = Serial.read();
    if (c == 'a') empezar(true);
    if (c == 'p') empezar(false);
  }
}
