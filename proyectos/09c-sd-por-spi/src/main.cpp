// Capítulo 9, proyecto c — Tarjeta microSD por SPI.
// Monta la tarjeta con la biblioteca SD del núcleo, informa del tipo
// y del tamaño, escribe y lee 256 KB para medir la velocidad y añade
// una línea a un registro CSV. Usa los pines SPI por defecto de cada
// placa (pins_arduino.h), que el programa imprime al arrancar.
#include <Arduino.h>
#include <SD.h>
#include <SPI.h>
#include <esp_timer.h>

constexpr uint32_t RELOJ_SPI = 20000000;  // 20 MHz; baja a 4 MHz si
                                          // hay errores (cables largos)
constexpr size_t TAM_PRUEBA = 256 * 1024;
constexpr size_t TROZO = 4096;

static void medirVelocidad() {
  static uint8_t buf[TROZO];
  memset(buf, 0x5A, sizeof buf);
  int64_t t0 = esp_timer_get_time();
  File f = SD.open("/prueba.bin", FILE_WRITE);
  for (size_t n = 0; n < TAM_PRUEBA; n += TROZO) f.write(buf, TROZO);
  f.close();
  int64_t t1 = esp_timer_get_time();
  f = SD.open("/prueba.bin", FILE_READ);
  while (f.read(buf, TROZO) == TROZO) {
  }
  f.close();
  int64_t t2 = esp_timer_get_time();
  Serial.printf("Escritura %.0f KB/s, lectura %.0f KB/s\n",
                TAM_PRUEBA / 1.024 / (t1 - t0) * 1000.0,
                TAM_PRUEBA / 1.024 / (t2 - t1) * 1000.0);
  SD.remove("/prueba.bin");
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Serial.printf("\nSPI: SCK=%d MISO=%d MOSI=%d CS=%d\n", SCK, MISO,
                MOSI, SS);
  SPI.begin(SCK, MISO, MOSI, SS);
  if (!SD.begin(SS, SPI, RELOJ_SPI)) {
    Serial.println("No se pudo montar la tarjeta (mira la tabla de "
                   "fallos del capítulo)");
    return;
  }
  const char* tipos[] = {"ninguna", "MMC", "SD", "SDHC/SDXC", "?"};
  uint8_t tipo = SD.cardType();
  Serial.printf("Tarjeta %s de %llu MB; FAT con %llu MB usados\n",
                tipos[min<uint8_t>(tipo, 4)],
                SD.cardSize() / (1024 * 1024),
                SD.usedBytes() / (1024 * 1024));
  medirVelocidad();
  File f = SD.open("/registro.csv", FILE_APPEND);
  f.printf("%lu,%lu\n", (unsigned long)millis(),
           (unsigned long)ESP.getFreeHeap());
  Serial.printf("registro.csv: %u bytes\n", (unsigned)f.size());
  f.close();
}

void loop() {
  delay(1000);
}
