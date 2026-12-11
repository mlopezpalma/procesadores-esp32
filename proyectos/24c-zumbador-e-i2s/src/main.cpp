// Capítulo 24 — Zumbador pasivo y audio I2S con el MAX98357A.
// El zumbador suena con ledcWriteTone() (LEDC, capítulo 5): una escala
// de notas sin bloquear el bucle. Una tarea aparte genera un seno de
// FREC_SENO_HZ, en 16 bits y a FS_HZ, y lo envía por I2S (capítulo 14)
// al MAX98357A con la clase I2SClass del núcleo 3.x.
// Órdenes por el monitor serie:
//   z      toca la escala en el zumbador
//   s      enciende o apaga el seno
//   + / -  sube o baja la amplitud del seno en pasos de 3 dB
#include <Arduino.h>
#include <ESP_I2S.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_ZUMBADOR = 18;  // zumbador pasivo con transistor
constexpr int PIN_BCLK = 26;      // reloj de bit -> BCLK
constexpr int PIN_WS = 25;        // selección de palabra -> LRC
constexpr int PIN_DOUT = 22;      // datos -> DIN del MAX98357A
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_ZUMBADOR = 18;
constexpr int PIN_BCLK = 21, PIN_WS = 22, PIN_DOUT = 23;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_ZUMBADOR = 10;
constexpr int PIN_BCLK = 2, PIN_WS = 3, PIN_DOUT = 4;
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_ZUMBADOR = 4;
constexpr int PIN_BCLK = 6, PIN_WS = 7, PIN_DOUT = 10;
#else  // ESP32-S2 y ESP32-S3
constexpr int PIN_ZUMBADOR = 4;
constexpr int PIN_BCLK = 6, PIN_WS = 7, PIN_DOUT = 15;
#endif

constexpr uint32_t FS_HZ = 16000;        // muestras por segundo
constexpr float FREC_SENO_HZ = 440.0f;   // la del diapasón
constexpr size_t MUESTRAS_BLOQUE = 256;  // pares izquierda/derecha

I2SClass i2s;
volatile bool senoActivo = true;
volatile float amplitud = 0.25f;  // fracción del fondo de escala

// Escala de do mayor para el zumbador (Hz) y paso actual.
constexpr uint16_t NOTAS[] = {262, 294, 330, 349, 392, 440, 494, 523};
constexpr uint32_t DURACION_NOTA_MS = 200;
int notaActual = -1;  // -1: en silencio
uint32_t tNota = 0;

void tareaAudio(void*) {
  static int16_t bloque[2 * MUESTRAS_BLOQUE];
  float fase = 0.0f;
  const float paso = 2.0f * PI * FREC_SENO_HZ / FS_HZ;
  for (;;) {
    for (size_t i = 0; i < MUESTRAS_BLOQUE; i++) {
      const float a = senoActivo ? amplitud : 0.0f;
      const int16_t m = int16_t(a * 32767.0f * sinf(fase));
      bloque[2 * i] = m;      // canal izquierdo
      bloque[2 * i + 1] = m;  // canal derecho
      fase += paso;
      if (fase > 2.0f * PI) fase -= 2.0f * PI;
    }
    // write() espera si la cola DMA está llena: marca el ritmo.
    i2s.write(reinterpret_cast<uint8_t*>(bloque), sizeof(bloque));
  }
}

void avanzarZumbador() {
  if (notaActual < 0 || millis() - tNota < DURACION_NOTA_MS) return;
  tNota = millis();
  notaActual++;
  if (notaActual >= int(sizeof(NOTAS) / sizeof(NOTAS[0]))) {
    ledcWriteTone(PIN_ZUMBADOR, 0);  // frecuencia 0: silencio
    notaActual = -1;
    return;
  }
  ledcWriteTone(PIN_ZUMBADOR, NOTAS[notaActual]);
}

void leerOrden() {
  if (!Serial.available()) return;
  const char c = Serial.read();
  if (c == 'z') {
    notaActual = 0;
    tNota = millis();
    ledcWriteTone(PIN_ZUMBADOR, NOTAS[0]);
  } else if (c == 's') senoActivo = !senoActivo;
  else if (c == '+') amplitud = min(1.0f, amplitud * 1.4125f);
  else if (c == '-') amplitud = amplitud / 1.4125f;
  else return;
  Serial.printf("seno %s, amplitud %.3f (%.1f dBFS)\n",
                senoActivo ? "sí" : "no", amplitud,
                20.0f * log10f(amplitud));
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  ledcAttach(PIN_ZUMBADOR, 1000, 10);  // la frecuencia la cambia
  ledcWriteTone(PIN_ZUMBADOR, 0);      // ledcWriteTone() después
  i2s.setPins(PIN_BCLK, PIN_WS, PIN_DOUT);
  if (!i2s.begin(I2S_MODE_STD, FS_HZ, I2S_DATA_BIT_WIDTH_16BIT,
                 I2S_SLOT_MODE_STEREO)) {
    Serial.println("i2s.begin ha fallado");
  }
  xTaskCreate(tareaAudio, "audio", 4096, nullptr, 5, nullptr);
  Serial.println("Listo. Órdenes: z, s, +, -");
}

void loop() {
  leerOrden();
  avanzarZumbador();
}
