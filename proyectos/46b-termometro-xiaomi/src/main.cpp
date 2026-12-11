// Capítulo 46b — Escucha termómetros Xiaomi LYWSD03MMC con el firmware
// ATC/pvvx sin conectarse: todo va en los datos de servicio 0x181A
// del anuncio. Entiende los dos formatos del firmware:
//   pvvx (15 B tras el UUID, little-endian, 0,01 °C y 0,01 %)
//   atc1441 (13 B tras el UUID, big-endian, 0,1 °C y 1 %)
// El contador de medidas evita imprimir dos veces el mismo dato.
#include <Arduino.h>
#include <NimBLEDevice.h>

// UUID de 16 bits del SIG (el literal suelto sería ambiguo).
inline NimBLEUUID uuid16(uint16_t v) { return NimBLEUUID(v); }

struct Lectura {
  float temperatura;  // °C
  float humedad;      // %
  uint16_t mv;        // tensión de la pila
  uint8_t pct;        // nivel de batería
  uint8_t contador;   // cambia con cada medida nueva
};

uint8_t ultimoContador[8];  // para 8 termómetros como mucho
String direcciones[8];

bool decodificarPvvx(const std::string& d, Lectura& l) {
  if (d.size() != 15) return false;
  const uint8_t* b = reinterpret_cast<const uint8_t*>(d.data());
  // b[0..5] = MAC al revés; b[6..] = medidas, little-endian.
  l.temperatura = int16_t(b[6] | b[7] << 8) / 100.0f;
  l.humedad = uint16_t(b[8] | b[9] << 8) / 100.0f;
  l.mv = uint16_t(b[10] | b[11] << 8);
  l.pct = b[12];
  l.contador = b[13];  // b[14] = flags
  return true;
}

bool decodificarAtc(const std::string& d, Lectura& l) {
  if (d.size() != 13) return false;
  const uint8_t* b = reinterpret_cast<const uint8_t*>(d.data());
  // b[0..5] = MAC en orden normal; b[6..] = medidas, big-endian.
  l.temperatura = int16_t(b[6] << 8 | b[7]) / 10.0f;
  l.humedad = b[8];
  l.pct = b[9];
  l.mv = uint16_t(b[10] << 8 | b[11]);
  l.contador = b[12];
  return true;
}

// Devuelve true si la medida es nueva para esa dirección.
bool esNueva(const String& dir, uint8_t contador) {
  for (int i = 0; i < 8; i++) {
    if (direcciones[i] == dir) {
      if (ultimoContador[i] == contador) return false;
      ultimoContador[i] = contador;
      return true;
    }
    if (direcciones[i].isEmpty()) {
      direcciones[i] = dir;
      ultimoContador[i] = contador;
      return true;
    }
  }
  return true;  // tabla llena: imprime siempre
}

class AlEscanear : public NimBLEScanCallbacks {
  void onResult(const NimBLEAdvertisedDevice* d) override {
    const std::string datos = d->getServiceData(uuid16(0x181A));
    if (datos.empty()) return;
    Lectura l;
    const char* formato = "pvvx";
    if (!decodificarPvvx(datos, l)) {
      formato = "atc1441";
      if (!decodificarAtc(datos, l)) return;  // otro formato
    }
    const String dir = d->getAddress().toString().c_str();
    if (!esNueva(dir, l.contador)) return;
    Serial.printf("%s %-7s %5.2f °C %5.1f %% %4u mV %3u %% n=%u "
                  "rssi=%d\n",
                  dir.c_str(), formato, l.temperatura, l.humedad, l.mv,
                  l.pct, l.contador, d->getRSSI());
  }
} alEscanear;

void setup() {
  Serial.begin(115200);
  delay(1500);
  NimBLEDevice::init("");
  NimBLEScan* escaner = NimBLEDevice::getScan();
  // Pasivo: el dato va en el anuncio y así no se gasta la pila del
  // termómetro contestando peticiones de escaneo.
  escaner->setActiveScan(false);
  escaner->setScanCallbacks(&alEscanear, true);
  escaner->setInterval(100);
  escaner->setWindow(100);
  escaner->setMaxResults(0);
  escaner->start(0, false, true);
  Serial.println("Escuchando termómetros (servicio 0x181A)...");
}

void loop() {}
