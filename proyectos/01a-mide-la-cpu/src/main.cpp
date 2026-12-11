// Capítulo 1 — Mide la CPU.
// Cuenta ciclos de reloj para medir la frecuencia real, el coste de un
// CRC-32 por byte y la velocidad de la coma flotante (float y double),
// y repite la medida en cada frecuencia que acepte el chip.
#include <Arduino.h>
#include <esp_cpu.h>
#include <esp_timer.h>

constexpr size_t TAM_BLOQUE = 4096;  // bytes que recorre el CRC
constexpr int REPETICIONES = 20;      // pasadas del CRC por medida
constexpr int TERMINOS = 20000;       // términos de la serie en coma
constexpr uint32_t FRECUENCIAS[] = {240, 160, 120, 96, 80};  // MHz

static uint8_t bloque[TAM_BLOQUE];

// CRC-32 bit a bit: solo desplazamientos, XOR y saltos (trabajo entero)
uint32_t crc32(const uint8_t *datos, size_t n) {
  uint32_t crc = 0xFFFFFFFF;
  for (size_t i = 0; i < n; i++) {
    crc ^= datos[i];
    for (int b = 0; b < 8; b++) {
      crc = (crc >> 1) ^ (0xEDB88320 & (0 - (crc & 1)));
    }
  }
  return ~crc;
}

// Serie de Leibniz para pi/4 con el tipo que se pida (float o double)
template <typename T>
T serie(int n) {
  T suma = 0;
  T signo = 1;
  for (int k = 0; k < n; k++) {
    suma += signo / (2 * k + 1);
    signo = -signo;
  }
  return suma;
}

// Frecuencia real: ciclos de CPU contados durante 100 ms de esp_timer
float mideMHz() {
  const uint32_t c0 = esp_cpu_get_cycle_count();
  const int64_t t0 = esp_timer_get_time();
  while (esp_timer_get_time() - t0 < 100000) {
  }
  const uint32_t c1 = esp_cpu_get_cycle_count();
  const int64_t t1 = esp_timer_get_time();
  return float(c1 - c0) / float(t1 - t0);  // ciclos por µs = MHz
}

// Ciclos que cuesta cada byte del CRC (media de REPETICIONES pasadas)
float ciclosPorByte(uint32_t &resultado) {
  const uint32_t c0 = esp_cpu_get_cycle_count();
  for (int r = 0; r < REPETICIONES; r++) {
    resultado = crc32(bloque, TAM_BLOQUE);
  }
  const uint32_t c1 = esp_cpu_get_cycle_count();
  return float(c1 - c0) / (float(REPETICIONES) * TAM_BLOQUE);
}

// Ciclos por término de la serie con el tipo T
template <typename T>
float ciclosPorTermino(T &resultado) {
  const uint32_t c0 = esp_cpu_get_cycle_count();
  resultado = serie<T>(TERMINOS);
  const uint32_t c1 = esp_cpu_get_cycle_count();
  return float(c1 - c0) / TERMINOS;
}

void medirA(uint32_t mhz) {
  Serial.flush();  // vacía la UART antes de cambiar el reloj
  if (!setCpuFrequencyMhz(mhz)) {
    Serial.printf("%4lu MHz: el chip no admite esta frecuencia\n",
                  (unsigned long)mhz);
    return;
  }
  uint32_t crc;
  float pi4f;
  double pi4d;
  const float real = mideMHz();
  const float cpb = ciclosPorByte(crc);
  const float cf = ciclosPorTermino<float>(pi4f);
  const float cd = ciclosPorTermino<double>(pi4d);
  const float usCrc = cpb * TAM_BLOQUE / real;  // µs por bloque
  Serial.printf("%4lu | %7.1f | %6.1f | %8.0f | %6.1f | %7.1f\n",
                (unsigned long)mhz, real, cpb, usCrc, cf, cd);
  Serial.printf("       (CRC %08lX, 4·serie float %.5f, double %.8f)\n",
                (unsigned long)crc, 4 * pi4f, 4 * pi4d);
}

void setup() {
  Serial.begin(115200);
  delay(1500);  // tiempo para abrir el monitor serie
  const uint32_t inicial = getCpuFrequencyMhz();  // la del arranque
  for (size_t i = 0; i < TAM_BLOQUE; i++) {
    bloque[i] = uint8_t(i * 31 + 7);  // datos fijos: el CRC se repite
  }
  Serial.printf("Chip %s, XTAL %lu MHz, APB %lu Hz\n",
                ESP.getChipModel(),
                (unsigned long)getXtalFrequencyMhz(),
                (unsigned long)getApbFrequency());
  Serial.println("MHz | medida | cic/B | µs/4KB | c/float | c/double");
  for (uint32_t f : FRECUENCIAS) {
    medirA(f);
  }
  setCpuFrequencyMhz(inicial);  // vuelve a la frecuencia de arranque
  Serial.printf("Fin. CPU a %lu MHz\n",
                (unsigned long)getCpuFrequencyMhz());
}

void loop() {
  delay(1000);
}
