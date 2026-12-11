// Capítulo 9, proyecto d — PSRAM frente a SRAM interna.
// Informa de la memoria libre de cada tipo, reserva 512 KB en PSRAM
// con ps_malloc (si la hay) y compara la velocidad de escritura y de
// copia (memcpy) de un bloque de 64 KB en SRAM interna y en PSRAM.
#include <Arduino.h>
#include <esp_heap_caps.h>
#include <esp_timer.h>

constexpr size_t BLOQUE = 64 * 1024;
constexpr int REPETICIONES = 20;

// MB/s al escribir 'BLOQUE' bytes y al copiar de 'a' a 'b'.
static void medir(const char* nombre, uint8_t* a, uint8_t* b) {
  int64_t t0 = esp_timer_get_time();
  for (int r = 0; r < REPETICIONES; r++) memset(a, r, BLOQUE);
  int64_t t1 = esp_timer_get_time();
  for (int r = 0; r < REPETICIONES; r++) memcpy(b, a, BLOQUE);
  int64_t t2 = esp_timer_get_time();
  double mb = double(BLOQUE) * REPETICIONES / 1e6;
  Serial.printf("%-14s memset %7.1f MB/s   memcpy %7.1f MB/s\n", nombre,
                mb / ((t1 - t0) / 1e6), mb / ((t2 - t1) / 1e6));
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Serial.printf("\n%s\n", ESP.getChipModel());
  Serial.printf("SRAM interna libre: %u KB (bloque mayor %u KB)\n",
                heap_caps_get_free_size(MALLOC_CAP_INTERNAL) / 1024,
                heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL) /
                    1024);
  Serial.printf("PSRAM: %s, %lu KB en total, %lu KB libres\n",
                psramFound() ? "sí" : "no",
                (unsigned long)(ESP.getPsramSize() / 1024),
                (unsigned long)(ESP.getFreePsram() / 1024));

  auto* a = (uint8_t*)heap_caps_malloc(BLOQUE, MALLOC_CAP_INTERNAL);
  auto* b = (uint8_t*)heap_caps_malloc(BLOQUE, MALLOC_CAP_INTERNAL);
  medir("SRAM → SRAM", a, b);
  if (!psramFound()) {
    Serial.println("Sin PSRAM: el resto de la prueba no se hace.");
    return;
  }
  auto* p = (uint8_t*)ps_malloc(512 * 1024);  // 512 KB que no caben
  Serial.printf("ps_malloc(512 KB) en %p\n", p);  // en la SRAM
  auto* q = (uint8_t*)heap_caps_malloc(BLOQUE, MALLOC_CAP_SPIRAM);
  medir("PSRAM → PSRAM", p, q);
  medir("SRAM → PSRAM", a, q);
  medir("PSRAM → SRAM", p, b);
}

void loop() {
  delay(1000);
}
