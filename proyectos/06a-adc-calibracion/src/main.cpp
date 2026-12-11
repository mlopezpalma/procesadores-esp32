// Capítulo 6 — ADC: lectura bruta, conversión ingenua y calibrada.
// En ESP32 y S2 el propio DAC barre de 0 a 255 y el ADC lo lee (une
// PIN_DAC con PIN_ADC): sale una tabla CSV para dibujar las curvas.
// En las demás variantes se lee un potenciómetro cada medio segundo.
// Columnas: codigo_dac, bruto (0-4095), mv_ingenuo, mv_calibrado.
#include <Arduino.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr uint8_t PIN_ADC = 34;  // ADC1_CH6, solo entrada
constexpr uint8_t PIN_DAC = 25;  // DAC canal 0
#elif CONFIG_IDF_TARGET_ESP32S2
constexpr uint8_t PIN_ADC = 1;   // ADC1_CH0
constexpr uint8_t PIN_DAC = 17;  // DAC canal 0
#elif CONFIG_IDF_TARGET_ESP32S3
constexpr uint8_t PIN_ADC = 1;   // ADC1_CH0
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr uint8_t PIN_ADC = 3;   // ADC1_CH3 (GPIO2 es de arranque)
#elif CONFIG_IDF_TARGET_ESP32C6 || CONFIG_IDF_TARGET_ESP32H2
constexpr uint8_t PIN_ADC = 2;   // C6: ADC1_CH2; H2: ADC1_CH1
#endif

constexpr int PROMEDIO = 16;             // lecturas por punto
constexpr float MV_FONDO_INGENUO = 3300; // lo que supone el novato

void medir(int codigoDac) {
  uint32_t bruto = 0, mv = 0;
  for (int i = 0; i < PROMEDIO; i++) {
    bruto += analogRead(PIN_ADC);           // 0-4095, sin corregir
    mv += analogReadMilliVolts(PIN_ADC);    // corregido con eFuse
  }
  bruto /= PROMEDIO;
  mv /= PROMEDIO;
  const float ingenuo = bruto * MV_FONDO_INGENUO / 4095.0f;
  Serial.printf("%d,%lu,%.0f,%lu\n", codigoDac, bruto, ingenuo, mv);
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  analogReadResolution(12);
  analogSetAttenuation(ADC_11db);  // 12 dB: el rango más amplio
  Serial.println("codigo_dac,bruto,mv_ingenuo,mv_calibrado");
#if SOC_DAC_SUPPORTED
  for (int codigo = 0; codigo <= 255; codigo += 5) {
    dacWrite(PIN_DAC, codigo);
    delay(5);                      // deja que la salida se asiente
    medir(codigo);
  }
  dacWrite(PIN_DAC, 0);
  Serial.println("# fin del barrido; ahora, lecturas libres");
#endif
}

void loop() {
  medir(-1);  // -1: no hay DAC detrás, es el potenciómetro
  delay(500);
}
