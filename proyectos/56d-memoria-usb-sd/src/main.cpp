// Capítulo 56d — Memoria USB (clase MSC) con una tarjeta SD.
// El PC ve la tarjeta como un disco: lee y escribe sectores de 512 B
// por SCSI sobre USB y el ESP32 solo los copia de y a la SD por SPI.
// Mientras el PC tiene el disco, la placa NO toca sus archivos: dos
// sistemas de archivos sobre el mismo disco se lo estropean.
// BOOT: la placa «saca» el disco, añade una línea a registro.txt
// y lo vuelve a «meter»; el PC ve el archivo nuevo.
#include <Arduino.h>
#include <SPI.h>
#include <SD.h>
#include "USB.h"
#include "USBMSC.h"

constexpr int PIN_SD_CS = 10;    // FSPI por defecto en S2 y S3
constexpr int PIN_SD_MOSI = 11;
constexpr int PIN_SD_SCK = 12;
constexpr int PIN_SD_MISO = 13;
constexpr int PIN_BOOT = 0;
constexpr uint32_t SECTOR = 512;

USBMSC msc;
uint8_t tmp[SECTOR];              // para accesos que no empiezan en 0

int32_t alLeer(uint32_t lba, uint32_t ofs, void *buf, uint32_t n) {
  uint8_t *p = (uint8_t *)buf;
  for (uint32_t hecho = 0; hecho < n; lba++, ofs = 0) {
    if (!SD.readRAW(tmp, lba)) return -1;      // error de lectura
    uint32_t m = min(SECTOR - ofs, n - hecho);
    memcpy(p + hecho, tmp + ofs, m);
    hecho += m;
  }
  return n;
}

int32_t alEscribir(uint32_t lba, uint32_t ofs, uint8_t *buf,
                   uint32_t n) {
  for (uint32_t hecho = 0; hecho < n; lba++, ofs = 0) {
    uint32_t m = min(SECTOR - ofs, n - hecho);
    if (m < SECTOR && !SD.readRAW(tmp, lba)) return -1;
    memcpy(tmp + ofs, buf + hecho, m);           // leer, cambiar,
    if (!SD.writeRAW(tmp, lba)) return -1;       // escribir
    hecho += m;
  }
  return n;
}

bool alArrancarParar(uint8_t energia, bool arrancar, bool expulsar) {
  Serial.printf("SCSI START STOP: start=%d eject=%d\n", arrancar,
                expulsar);
  return true;
}

void anotar() {                   // solo con el disco fuera del PC
  msc.mediaPresent(false);
  delay(500);                     // el PC ve «sin medio»
  SD.end();                       // vuelve a leer la FAT del disco:
  SD.begin(PIN_SD_CS, SPI, 20000000);   // el PC pudo cambiarla
  File f = SD.open("/registro.txt", FILE_APPEND);
  if (f) f.printf("t=%lu ms: anotado por el ESP32\n", millis());
  f.close();                      // vacía la caché a la tarjeta
  msc.mediaPresent(true);
  Serial.println("registro.txt actualizado");
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_BOOT, INPUT_PULLUP);
  SPI.begin(PIN_SD_SCK, PIN_SD_MISO, PIN_SD_MOSI, PIN_SD_CS);
  if (!SD.begin(PIN_SD_CS, SPI, 20000000)) {   // SCK a 20 MHz
    Serial.println("Sin tarjeta SD: revisa conexiones y formato");
    return;
  }
  uint32_t sectores = SD.numSectors();
  Serial.printf("SD: %lu sectores de %u B = %llu MB\n",
                (unsigned long)sectores, SD.sectorSize(),
                (unsigned long long)sectores * SECTOR >> 20);
  msc.vendorID("Fabrica");         // 8 caracteres como mucho
  msc.productID("Memoria 56d");    // 16 como mucho
  msc.productRevision("1.0");      // 4 como mucho
  msc.onRead(alLeer);
  msc.onWrite(alEscribir);
  msc.onStartStop(alArrancarParar);
  msc.mediaPresent(true);
  msc.begin(sectores, SECTOR);
  USB.manufacturerName("Fabrica de Agentes");
  USB.productName("Memoria 56d");
  USB.begin();
}

void loop() {
  static bool antes = false;
  bool ahora = digitalRead(PIN_BOOT) == LOW;
  if (ahora && !antes) anotar();
  antes = ahora;
  delay(20);
}
