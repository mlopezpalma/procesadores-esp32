// Capítulo 22, proyecto 22a — HC-SR04: distancia por tiempo de vuelo
// con la velocidad del sonido calculada para la temperatura del aire.
// El eco se cronometra con una interrupción en los dos flancos de
// ECHO (sin pulseIn, que bloquea). Cada 60 ms un disparo; cada 5
// disparos se imprime la mediana. Orden «t 31.5»: temperatura en °C.
#include <Arduino.h>
#include <esp_timer.h>
#include <algorithm>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_TRIG = 25, PIN_ECHO = 26;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_TRIG = 2, PIN_ECHO = 3;  // el 4 y el 5 son de arranque
#else  // S2, S3, C3 y H2
constexpr int PIN_TRIG = 4, PIN_ECHO = 5;
#endif
constexpr uint32_t CICLO_MS = 60;      // entre disparos
constexpr int64_t TIEMPO_MAX_US = 30000;  // sin eco: fuera de alcance
constexpr int N = 5;                   // disparos por medida

volatile int64_t tSubida = 0, tBajada = 0;
volatile bool eco = false;
float temperatura = 20.0f;             // °C

// Velocidad del sonido en aire seco: c = √(γ·R·T/M).
static float velocidadSonido(float celsius) {
  const float gamma = 1.4f, R = 8.314462f, M = 0.0289645f;
  return sqrtf(gamma * R * (celsius + 273.15f) / M);
}

static void IRAM_ATTR alEco() {
  int64_t t = esp_timer_get_time();
  if (digitalRead(PIN_ECHO)) {
    tSubida = t;
  } else {
    tBajada = t;
    eco = true;
  }
}

static void disparar() {
  eco = false;
  digitalWrite(PIN_TRIG, HIGH);  // pulso de 10 µs
  delayMicroseconds(10);
  digitalWrite(PIN_TRIG, LOW);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_TRIG, OUTPUT);
  pinMode(PIN_ECHO, INPUT);
  attachInterrupt(PIN_ECHO, alEco, CHANGE);
}

void loop() {
  if (Serial.available() && Serial.peek() == 't') {
    Serial.read();
    temperatura = Serial.parseFloat();
    Serial.printf("T = %.1f °C: c = %.2f m/s\n", temperatura,
                  velocidadSonido(temperatura));
  }
  float tiempos[N];
  int validos = 0;
  for (int i = 0; i < N; i++) {
    uint32_t t0 = millis();
    disparar();
    while (!eco && millis() - t0 < CICLO_MS) delay(1);
    int64_t vuelo = tBajada - tSubida;
    if (eco && vuelo > 0 && vuelo < TIEMPO_MAX_US)
      tiempos[validos++] = vuelo;
    while (millis() - t0 < CICLO_MS) delay(1);  // deja morir los ecos
  }
  if (validos == 0) {
    Serial.println("sin eco: nada entre 2 cm y 4 m, o ECHO suelto");
    return;
  }
  std::sort(tiempos, tiempos + validos);
  float t = tiempos[validos / 2] * 1e-6f;       // mediana (s)
  float c = velocidadSonido(temperatura);
  Serial.printf("vuelo %.0f µs  d = %.1f cm (a %.1f °C)  "
                "d con 343 m/s = %.1f cm\n", t * 1e6f,
                c * t / 2 * 100, temperatura, 343.0f * t / 2 * 100);
}
