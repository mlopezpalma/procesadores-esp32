// Capítulo 24 — Tira WS2812 con limitador de corriente por software.
// Antes de enviar cada imagen, estima la corriente de la tira con la
// fórmula del capítulo (20 mA por canal a 255, hipótesis) y, si pasa
// del presupuesto de la fuente, escala todos los colores por igual.
// Órdenes por el monitor serie:
//   w        blanco al máximo (el peor caso)
//   a        arcoíris que gira
//   p NNNN   presupuesto en mA (por defecto, 1000)
#include <Arduino.h>
#include <Adafruit_NeoPixel.h>

#if CONFIG_IDF_TARGET_ESP32 || CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_DATOS = 18;  // DIN de la tira, con 330 ohm en serie
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_DATOS = 10;
#else  // ESP32-S2, ESP32-S3 y ESP32-C3
constexpr int PIN_DATOS = 4;
#endif

constexpr uint16_t NUM_LED = 60;
constexpr float MA_POR_CANAL = 20.0f;  // canal a 255 (hipótesis)
constexpr float MA_REPOSO = 1.0f;      // por LED apagado (supuesto)
constexpr uint32_t PERIODO_MS = 20;    // 50 imágenes por segundo

Adafruit_NeoPixel tira(NUM_LED, PIN_DATOS, NEO_GRB + NEO_KHZ800);
uint8_t rojo[NUM_LED], verde[NUM_LED], azul[NUM_LED];
float presupuestoMa = 1000.0f;
char modo = 'a';

// Corriente estimada (mA) de la imagen que hay en los vectores.
float estimarMa() {
  uint32_t suma = 0;  // suma de los tres canales de todos los LED
  for (uint16_t i = 0; i < NUM_LED; i++) {
    suma += rojo[i] + verde[i] + azul[i];
  }
  return NUM_LED * MA_REPOSO + suma * (MA_POR_CANAL / 255.0f);
}

// Envía la imagen escalada para no pasar del presupuesto.
void mostrar() {
  const float pedida = estimarMa();
  const float fijo = NUM_LED * MA_REPOSO;
  float factor = 1.0f;
  if (pedida > presupuestoMa && pedida > fijo) {
    factor = (presupuestoMa - fijo) / (pedida - fijo);
    factor = constrain(factor, 0.0f, 1.0f);
  }
  for (uint16_t i = 0; i < NUM_LED; i++) {
    tira.setPixelColor(i, uint8_t(rojo[i] * factor),
                       uint8_t(verde[i] * factor),
                       uint8_t(azul[i] * factor));
  }
  tira.show();  // NUM_LED x 24 bits a 800 kbit/s
  static uint32_t tAviso = 0;
  if (millis() - tAviso > 1000) {
    tAviso = millis();
    Serial.printf("pedida %.0f mA  factor %.2f  enviada %.0f mA\n",
                  pedida, factor, fijo + (pedida - fijo) * factor);
  }
}

void dibujar(uint32_t t) {
  for (uint16_t i = 0; i < NUM_LED; i++) {
    if (modo == 'w') {
      rojo[i] = verde[i] = azul[i] = 255;
    } else {  // arcoíris: tono que avanza con el tiempo
      const uint16_t tono = (i * 65536UL / NUM_LED + t * 20) & 0xFFFF;
      const uint32_t c = Adafruit_NeoPixel::ColorHSV(tono, 255, 255);
      rojo[i] = c >> 16;
      verde[i] = c >> 8;
      azul[i] = c;
    }
  }
}

void leerOrden() {
  if (!Serial.available()) return;
  String linea = Serial.readStringUntil('\n');
  linea.trim();
  if (linea == "w" || linea == "a") modo = linea[0];
  else if (linea.startsWith("p")) {
    presupuestoMa = max(100L, linea.substring(1).toInt());
  }
  Serial.printf("modo %c, presupuesto %.0f mA\n", modo, presupuestoMa);
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  tira.begin();
  tira.clear();
  tira.show();
  Serial.printf("%u LED en GPIO%d. Órdenes: w, a, p NNNN\n",
                NUM_LED, PIN_DATOS);
}

void loop() {
  static uint32_t tPrevio = 0;
  leerOrden();
  if (millis() - tPrevio >= PERIODO_MS) {
    tPrevio = millis();
    dibujar(tPrevio);
    mostrar();
  }
}
