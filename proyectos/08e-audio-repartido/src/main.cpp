// Capítulo 8, caso 5 — Audio: filtro FIR y FFT en núcleos distintos.
// La captura I2S se simula con bloques sintéticos de 256 muestras a
// 48 kHz (un tono de 1 kHz con ruido); con un micrófono INMP441 se
// leerían con la biblioteca ESP_I2S (capítulo 14). Cada bloque pasa
// por un FIR paso banda y por una FFT que localiza el pico. Se mide
// cuántos bloques por segundo salen y el margen sobre el tiempo real.
#include <Arduino.h>
#include <esp_timer.h>

constexpr int NUCLEOS = portNUM_PROCESSORS;
constexpr int N = 256;            // muestras por bloque (FFT de 256)
constexpr int TAPS = 96;          // coeficientes del FIR
constexpr float FS = 48000.0f;    // Hz de muestreo
constexpr int BUFERES = 4;
constexpr int BLOQUES = 600;      // bloques por medida

struct Bloque {
  float x[N];       // muestras de entrada
  float y[N];       // salida del FIR
  float im[N];      // parte imaginaria para la FFT
};
static Bloque bloques[BUFERES];
static float coef[TAPS];
static float cosT[N / 2], senT[N / 2];
static float historia[TAPS];  // cola del bloque anterior para el FIR
static QueueHandle_t libres, crudos, filtrados;
static SemaphoreHandle_t fin;
static volatile uint32_t picoHz = 0;

// ---------------- Captura simulada ---------------------------------
static void capturar(Bloque* b, uint32_t k) {
  static uint32_t semilla = 1;
  for (int i = 0; i < N; i++) {
    semilla = semilla * 1664525u + 1013904223u;
    float r = int32_t(semilla >> 16 & 0xFFFF) / 65536.0f - 0.5f;
    b->x[i] = sinf(2 * PI * 1000.0f * (k * N + i) / FS) + 0.2f * r;
  }
}

// ---------------- Etapa 1: FIR con la cola del bloque anterior -----
static void fir(Bloque* b) {
  for (int i = 0; i < N; i++) {
    float acc = 0;
    for (int k = 0; k < TAPS; k++) {
      int j = i - k;
      acc += coef[k] * (j >= 0 ? b->x[j] : historia[TAPS + j]);
    }
    b->y[i] = acc;
  }
  memcpy(historia, b->x + N - TAPS, sizeof historia);
}

// ---------------- Etapa 2: FFT de 256 y búsqueda del pico ----------
static void fftPico(Bloque* b) {
  float* re = b->y;
  float* im = b->im;
  memset(im, 0, sizeof b->im);
  for (int i = 1, j = 0; i < N; i++) {
    int bit = N >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) {
      std::swap(re[i], re[j]);
      std::swap(im[i], im[j]);
    }
  }
  for (int largo = 2; largo <= N; largo <<= 1) {
    int paso = N / largo;
    for (int i = 0; i < N; i += largo) {
      for (int k = 0; k < largo / 2; k++) {
        float wr = cosT[k * paso], wi = senT[k * paso];
        int a = i + k, c = a + largo / 2;
        float tr = re[c] * wr - im[c] * wi;
        float ti = re[c] * wi + im[c] * wr;
        re[c] = re[a] - tr;
        im[c] = im[a] - ti;
        re[a] += tr;
        im[a] += ti;
      }
    }
  }
  int pico = 1;
  float mejor = 0;
  for (int k = 1; k < N / 2; k++) {
    float m = re[k] * re[k] + im[k] * im[k];
    if (m > mejor) {
      mejor = m;
      pico = k;
    }
  }
  picoHz = uint32_t(pico * FS / N);  // resolución FS/N = 187,5 Hz
}

// ---------------- Tareas de la cadena ------------------------------
static void tareaCaptura(void*) {
  for (uint32_t k = 0; k < BLOQUES; k++) {
    Bloque* b;
    xQueueReceive(libres, &b, portMAX_DELAY);
    capturar(b, k);
    xQueueSend(crudos, &b, portMAX_DELAY);
  }
  vTaskDelete(nullptr);
}

static void tareaFir(void*) {
  for (uint32_t k = 0; k < BLOQUES; k++) {
    Bloque* b;
    xQueueReceive(crudos, &b, portMAX_DELAY);
    fir(b);
    xQueueSend(filtrados, &b, portMAX_DELAY);
  }
  vTaskDelete(nullptr);
}

static void tareaFft(void*) {
  for (uint32_t k = 0; k < BLOQUES; k++) {
    Bloque* b;
    xQueueReceive(filtrados, &b, portMAX_DELAY);
    fftPico(b);
    xQueueSend(libres, &b, portMAX_DELAY);
  }
  xSemaphoreGive(fin);
  vTaskDelete(nullptr);
}

// Lanza la cadena con cada etapa en su núcleo; devuelve bloques/s.
static double medir(BaseType_t nC, BaseType_t nF, BaseType_t nT) {
  xQueueReset(libres);
  xQueueReset(crudos);
  xQueueReset(filtrados);
  for (int i = 0; i < BUFERES; i++) {
    Bloque* b = &bloques[i];
    xQueueSend(libres, &b, 0);
  }
  int64_t t0 = esp_timer_get_time();
  xTaskCreatePinnedToCore(tareaCaptura, "cap", 4096, nullptr, 5,
                          nullptr, nC);
  xTaskCreatePinnedToCore(tareaFir, "fir", 4096, nullptr, 5, nullptr,
                          nF);
  xTaskCreatePinnedToCore(tareaFft, "fft", 4096, nullptr, 5, nullptr,
                          nT);
  xSemaphoreTake(fin, portMAX_DELAY);
  return BLOQUES * 1e6 / (esp_timer_get_time() - t0);
}

static void fila(const char* nombre, double bps) {
  double tiempoReal = FS / N;  // bloques/s que llegan de verdad
  Serial.printf("%-30s %8.1f %8.2f %6.0f%%\n", nombre, bps,
                bps / tiempoReal, 100.0 * tiempoReal / bps);
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  for (int k = 0; k < TAPS; k++) {  // paso banda 500–1500 Hz (Hann)
    float m = k - (TAPS - 1) / 2.0f;
    float h = m == 0 ? 2 * (1500 - 500) / FS
                     : (sinf(2 * PI * 1500 / FS * m) -
                        sinf(2 * PI * 500 / FS * m)) / (PI * m);
    coef[k] = h * 0.5f * (1 - cosf(2 * PI * k / (TAPS - 1)));
  }
  for (int k = 0; k < N / 2; k++) {
    cosT[k] = cosf(2 * PI * k / N);
    senT[k] = -sinf(2 * PI * k / N);
  }
  libres = xQueueCreate(BUFERES, sizeof(Bloque*));
  crudos = xQueueCreate(BUFERES, sizeof(Bloque*));
  filtrados = xQueueCreate(BUFERES, sizeof(Bloque*));
  fin = xSemaphoreCreateBinary();

  // Coste de cada etapa por separado (µs por bloque).
  int64_t t[4];
  t[0] = esp_timer_get_time();
  for (int i = 0; i < 100; i++) capturar(&bloques[0], i);
  t[1] = esp_timer_get_time();
  for (int i = 0; i < 100; i++) fir(&bloques[0]);
  t[2] = esp_timer_get_time();
  for (int i = 0; i < 100; i++) fftPico(&bloques[0]);
  t[3] = esp_timer_get_time();
  double c = (t[1] - t[0]) / 100.0, f = (t[2] - t[1]) / 100.0;
  double x = (t[3] - t[2]) / 100.0;
  Serial.printf("\n%s, %d núcleo(s)\n", ESP.getChipModel(), NUCLEOS);
  Serial.printf("µs/bloque: captura %.0f, FIR %.0f, FFT %.0f; "
                "llegan %.1f bloques/s\n", c, f, x, FS / N);
  Serial.println("Montaje                        bloques/s  x t.real"
                 "  carga");
  int u = NUCLEOS - 1;
  fila("1 núcleo", medir(u, u, u));
  if (NUCLEOS > 1) {
    // Se elige el reparto que deja menos trabajo al núcleo más cargado.
    double a = max(c + x, f), b = max(c + f, x), d = max(f + x, c);
    if (a <= b && a <= d) {
      fila("2 núcleos: FIR solo en 1", medir(0, 1, 0));
    } else if (b <= d) {
      fila("2 núcleos: FFT sola en 1", medir(0, 0, 1));
    } else {
      fila("2 núcleos: captura sola en 0", medir(0, 1, 1));
    }
  }
  Serial.printf("Pico detectado: %lu Hz (tono de 1000 Hz)\n",
                (unsigned long)picoHz);
}

void loop() {
  delay(1000);
}
