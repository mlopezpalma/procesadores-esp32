// Capítulo 9, proyecto b — LittleFS en la partición «littlefs».
// Lee data/config.json (subido con «pio run -t uploadfs»), añade una
// línea a un registro CSV en cada arranque, mide la velocidad de
// escritura y lectura de un archivo de 64 KB y lista el directorio.
#include <Arduino.h>
#include <LittleFS.h>
#include <esp_timer.h>

constexpr size_t TAM_PRUEBA = 64 * 1024;  // bytes del archivo de prueba
constexpr size_t TROZO = 512;             // bytes por escritura

static void leerConfiguracion() {
  File f = LittleFS.open("/config.json", "r");
  if (!f) {
    Serial.println("Sin /config.json: ¿hiciste uploadfs?");
    return;
  }
  Serial.print("config.json: ");
  while (f.available()) Serial.write(f.read());
  Serial.println();
  f.close();
}

static void anotarArranque() {
  bool nuevo = !LittleFS.exists("/registro.csv");
  File f = LittleFS.open("/registro.csv", "a");  // añadir al final
  if (nuevo) f.println("milis,heap_libre");
  f.printf("%lu,%lu\n", (unsigned long)millis(),
           (unsigned long)ESP.getFreeHeap());
  Serial.printf("registro.csv: %u bytes\n", (unsigned)f.size());
  f.close();
}

static void medirVelocidad() {
  static uint8_t buf[TROZO];
  memset(buf, 0xA5, sizeof buf);
  int64_t t0 = esp_timer_get_time();
  File f = LittleFS.open("/prueba.bin", "w");
  for (size_t n = 0; n < TAM_PRUEBA; n += TROZO) f.write(buf, TROZO);
  f.close();  // cerrar vacía las cachés: entra en la medida
  int64_t t1 = esp_timer_get_time();
  f = LittleFS.open("/prueba.bin", "r");
  while (f.read(buf, TROZO) == TROZO) {
  }
  f.close();
  int64_t t2 = esp_timer_get_time();
  Serial.printf("Escritura %.1f KB/s, lectura %.1f KB/s\n",
                TAM_PRUEBA / 1.024 / (t1 - t0) * 1000.0,
                TAM_PRUEBA / 1.024 / (t2 - t1) * 1000.0);
  LittleFS.remove("/prueba.bin");
}

static void listar() {
  File raiz = LittleFS.open("/");
  for (File f = raiz.openNextFile(); f; f = raiz.openNextFile()) {
    Serial.printf("  %-16s %6u bytes\n", f.name(), (unsigned)f.size());
  }
  Serial.printf("Usado %u de %u bytes\n",
                (unsigned)LittleFS.usedBytes(),
                (unsigned)LittleFS.totalBytes());
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  // formatear si falla, punto de montaje, archivos abiertos, etiqueta
  if (!LittleFS.begin(true, "/littlefs", 5, "littlefs")) {
    Serial.println("No se pudo montar LittleFS");
    return;
  }
  leerConfiguracion();
  anotarArranque();
  medirVelocidad();
  listar();
}

void loop() {
  delay(1000);
}
