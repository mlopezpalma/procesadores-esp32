// Capítulo 3 — Dónde vive cada cosa y cuánto cuesta llegar a ella.
// 1) Imprime el mapa de memoria que declara ESP-IDF (soc.h) y dónde
//    acaban una función, una constante, una variable y el montón.
// 2) Mide ciclos por byte al leer una tabla en flash (a través de la
//    caché) en frío y en caliente, y la misma tabla copiada a SRAM.
// 3) Mide una función en IRAM frente a la misma función en flash.
#include <Arduino.h>
#include <esp_cpu.h>
#include <esp_memory_utils.h>
#include <soc/soc.h>

constexpr size_t TAM_TABLA = 48 * 1024;  // bytes de la tabla
constexpr size_t TAM_PEQUENA = 4 * 1024;  // trozo que cabe en caché

// Tabla constante: el enlazador la deja en flash (.rodata)
const uint8_t tablaFlash[TAM_TABLA] = {1, 2, 3, 4, 5, 6, 7, 8};
uint8_t *tablaRam = nullptr;  // copia en SRAM (montón)
uint32_t contador = 0;        // variable global: SRAM (.bss)

// Suma de bytes; volatile impide que el compilador se salte lecturas
uint32_t sumaBytes(const volatile uint8_t *p, size_t n) {
  uint32_t s = 0;
  for (size_t i = 0; i < n; i++) {
    s += p[i];
  }
  return s;
}

// La misma cuenta, una vez en IRAM y otra en flash (sin «inline»,
// para que cada una se ejecute desde su memoria)
__attribute__((noinline)) uint32_t IRAM_ATTR cuentaIram(uint32_t n) {
  uint32_t x = 1;
  for (uint32_t i = 0; i < n; i++) x = x * 1103515245u + 12345u;
  return x;
}
__attribute__((noinline)) uint32_t cuentaFlash(uint32_t n) {
  uint32_t x = 1;
  for (uint32_t i = 0; i < n; i++) x = x * 1103515245u + 12345u;
  return x;
}

const char *zona(const void *p) {
  if (esp_ptr_in_iram(p) && esp_ptr_in_dram(p)) return "SRAM (I/D)";
  if (esp_ptr_in_iram(p)) return "IRAM";
  if (esp_ptr_in_dram(p)) return "DRAM";
  if (esp_ptr_in_drom(p)) return "flash (DROM)";
  if (esp_ptr_executable(p)) return "flash (IROM)";
  return "otra";
}

void dir(const char *nombre, const void *p) {
  Serial.printf("  %-18s %p  %-13s DMA:%s\n", nombre, p, zona(p),
                esp_ptr_dma_capable(p) ? "sí" : "no");
}

// Ciclos por byte al sumar n bytes de p
float ciclosPorByte(const uint8_t *p, size_t n, uint32_t &suma) {
  const uint32_t c0 = esp_cpu_get_cycle_count();
  suma = sumaBytes(p, n);
  return float(esp_cpu_get_cycle_count() - c0) / n;
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Serial.printf("%s a %lu MHz\n", ESP.getChipModel(),
                (unsigned long)getCpuFrequencyMhz());
  Serial.println("Mapa según soc.h:");
  Serial.printf("  IRAM %08X-%08X  DRAM %08X-%08X\n", SOC_IRAM_LOW,
                SOC_IRAM_HIGH, SOC_DRAM_LOW, SOC_DRAM_HIGH);
  Serial.printf("  IROM %08X-%08X  DROM %08X-%08X\n",
                (unsigned)SOC_IROM_LOW, (unsigned)SOC_IROM_HIGH,
                (unsigned)SOC_DROM_LOW, (unsigned)SOC_DROM_HIGH);

  tablaRam = (uint8_t *)malloc(TAM_TABLA);
  if (tablaRam == nullptr) {
    Serial.println("No hay SRAM libre para la copia");
    return;
  }
  int local = 0;  // variable local: en la pila de la tarea
  Serial.println("Dónde está cada cosa:");
  dir("cuentaIram()", (const void *)&cuentaIram);
  dir("cuentaFlash()", (const void *)&cuentaFlash);
  dir("tablaFlash[]", tablaFlash);
  dir("contador", &contador);
  dir("tablaRam (malloc)", tablaRam);
  dir("local (pila)", &local);

  uint32_t s1, s2, s3, s4;
  // 4 KB: caben en la caché; 48 KB: probablemente no
  const float p1 = ciclosPorByte(tablaFlash, TAM_PEQUENA, s1);
  const float p2 = ciclosPorByte(tablaFlash, TAM_PEQUENA, s2);
  const float g1 = ciclosPorByte(tablaFlash, TAM_TABLA, s3);
  memcpy(tablaRam, tablaFlash, TAM_TABLA);
  const float r1 = ciclosPorByte(tablaRam, TAM_TABLA, s4);
  Serial.println("Lectura (ciclos por byte):");
  Serial.printf("  flash 4 KB: 1.ª pasada %.2f, 2.ª %.2f\n", p1, p2);
  Serial.printf("  flash 48 KB: %.2f   SRAM 48 KB: %.2f\n", g1, r1);
  Serial.printf("  sumas %lu=%lu y %lu=%lu\n", (unsigned long)s1,
                (unsigned long)s2, (unsigned long)s3,
                (unsigned long)s4);

  for (int k = 0; k < 2; k++) {  // k = 0: en frío; k = 1: en caliente
    uint32_t c0 = esp_cpu_get_cycle_count();
    contador = cuentaIram(10000);
    const uint32_t ci = esp_cpu_get_cycle_count() - c0;
    c0 = esp_cpu_get_cycle_count();
    contador += cuentaFlash(10000);
    const uint32_t cf = esp_cpu_get_cycle_count() - c0;
    Serial.printf("  pasada %d: IRAM %lu ciclos, flash %lu ciclos\n",
                  k + 1, (unsigned long)ci, (unsigned long)cf);
  }
}

void loop() {
  delay(1000);
}
