// Capítulo 6 — Filtros digitales sobre el ADC.
// Un temporizador hardware marca 1000 muestras por segundo. Cada
// muestra pasa por una media móvil de N_MEDIA puntos y por un filtro
// exponencial con alfa = 1/2^DESPLAZA. Cada 10 muestras se imprime
// «bruto:x,media:y,exponencial:z», que el Serial Plotter dibuja.
#include <Arduino.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr uint8_t PIN_ADC = 34;  // ADC1_CH6
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr uint8_t PIN_ADC = 1;   // ADC1_CH0
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr uint8_t PIN_ADC = 3;   // ADC1_CH3
#else  // ESP32-C6 y ESP32-H2
constexpr uint8_t PIN_ADC = 2;
#endif

constexpr uint32_t FREC_MUESTREO = 1000;  // Hz
constexpr int N_MEDIA = 16;               // puntos de la media móvil
constexpr int DESPLAZA = 4;               // alfa = 1/16

volatile bool tocaMuestra = false;
void ARDUINO_ISR_ATTR marcarMuestra() { tocaMuestra = true; }

// Media móvil con suma acumulada: O(1) por muestra, no O(N).
class MediaMovil {
  uint16_t ventana[N_MEDIA] = {};
  uint32_t suma = 0;
  int indice = 0;
 public:
  uint16_t filtrar(uint16_t x) {
    suma += x - ventana[indice];   // entra la nueva, sale la vieja
    ventana[indice] = x;
    indice = (indice + 1) % N_MEDIA;
    return suma / N_MEDIA;
  }
};

// Filtro exponencial: y += alfa (x - y), en coma fija con 4 bits
// de fracción para no perder resolución al desplazar.
class Exponencial {
  int32_t estado = -1;  // y multiplicado por 16; -1 = sin iniciar
 public:
  uint16_t filtrar(uint16_t x) {
    const int32_t x16 = int32_t(x) << 4;
    if (estado < 0) estado = x16;
    estado += (x16 - estado) >> DESPLAZA;
    return estado >> 4;
  }
};

MediaMovil media;
Exponencial exponencial;

void setup() {
  Serial.begin(115200);
  delay(1500);
  analogReadResolution(12);
  hw_timer_t *t = timerBegin(1000000);           // tick de 1 us
  timerAttachInterrupt(t, &marcarMuestra);
  timerAlarm(t, 1000000 / FREC_MUESTREO, true, 0);
}

void loop() {
  static uint32_t n = 0;
  if (!tocaMuestra) return;
  tocaMuestra = false;
  const uint16_t x = analogRead(PIN_ADC);  // la ISR no lee el ADC
  const uint16_t m = media.filtrar(x);
  const uint16_t e = exponencial.filtrar(x);
  if (++n % 10 == 0) {
    Serial.printf("bruto:%u,media:%u,exponencial:%u\n", x, m, e);
  }
}
