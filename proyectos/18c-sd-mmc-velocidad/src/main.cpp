// Capítulo 18, proyecto c — Tarjeta SD: SDMMC de 4 y 1 bits frente a
// SPI, con el mismo cableado. Monta la tarjeta de tres maneras,
// escribe y lee 512 KB y mide la velocidad con esp_timer.
// Orden obligado: SDMMC primero y SPI al final, porque una tarjeta que
// entra en modo SPI ya no vuelve al modo SD hasta que se le quita la
// alimentación. Las medidas se hacen una vez por encendido.
#include <Arduino.h>
#include <SD.h>
#include <SD_MMC.h>
#include <SPI.h>
#include <esp_timer.h>

// Mismos hilos para los dos modos: D3 = CS, CMD = MOSI, D0 = MISO
#if CONFIG_IDF_TARGET_ESP32      // pines fijos del slot 1 (IO MUX)
constexpr int CLK = 14, CMD = 15, D0 = 2, D1 = 4, D2 = 12, D3 = 13;
#else                            // ESP32-S3: cualquier pin (matriz)
constexpr int CLK = 12, CMD = 11, D0 = 13, D1 = 14, D2 = 9, D3 = 10;
#endif
constexpr size_t TOTAL = 512 * 1024;   // bytes de la prueba
constexpr size_t TROZO = 4096;         // bytes por llamada
static uint8_t buf[TROZO];

// Escribe y lee TOTAL bytes en el sistema de archivos fs y mide
static void medir(fs::FS &fs, const char *nombre) {
  memset(buf, 0xA5, sizeof buf);
  int64_t t0 = esp_timer_get_time();
  File f = fs.open("/prueba.bin", FILE_WRITE);
  if (!f) {
    Serial.printf("%-16s no se puede crear el archivo\n", nombre);
    return;
  }
  for (size_t n = 0; n < TOTAL; n += TROZO) f.write(buf, TROZO);
  f.close();                          // close() vacía la caché
  int64_t t1 = esp_timer_get_time();
  f = fs.open("/prueba.bin", FILE_READ);
  size_t leidos = 0;
  while (f.available()) leidos += f.read(buf, TROZO);
  f.close();
  int64_t t2 = esp_timer_get_time();
  fs.remove("/prueba.bin");
  Serial.printf("%-16s escritura %6.0f KB/s  lectura %6.0f KB/s"
                "  (%u B)\n", nombre,
                TOTAL / 1.024 / (t1 - t0) * 1000.0,
                leidos / 1.024 / (t2 - t1) * 1000.0,
                unsigned(leidos));
}

static void probarSdmmc(bool unBit, int khz, const char *nombre) {
  if (unBit) SD_MMC.setPins(CLK, CMD, D0);
  else SD_MMC.setPins(CLK, CMD, D0, D1, D2, D3);
  if (!SD_MMC.begin("/sdcard", unBit, false, khz)) {
    Serial.printf("%-16s no monta (¿pull-ups? ¿cables?)\n", nombre);
    return;
  }
  if (!unBit) {
    Serial.printf("Tarjeta de %llu MB\n",
                  SD_MMC.cardSize() / (1024ULL * 1024ULL));
  }
  medir(SD_MMC, nombre);
  SD_MMC.end();
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Serial.println("\nSD: tres modos con el mismo cableado");
  probarSdmmc(false, SDMMC_FREQ_HIGHSPEED, "SDMMC 4b 40MHz");
  probarSdmmc(false, SDMMC_FREQ_DEFAULT, "SDMMC 4b 20MHz");
  probarSdmmc(true, SDMMC_FREQ_DEFAULT, "SDMMC 1b 20MHz");
  SPI.begin(CLK, D0, CMD, D3);        // SCK, MISO, MOSI, CS
  if (SD.begin(D3, SPI, 20000000)) {
    medir(SD, "SPI 20MHz");
    SD.end();
  } else {
    Serial.println("SPI no monta");
  }
  Serial.println("Hecho. Para repetir, quita y da la alimentación.");
}

void loop() {}
