// Capítulo 8, caso 1 — Cálculo repartido entre los dos núcleos.
// Mandelbrot, criba de primos y FFT: cada trabajo se ejecuta en un
// núcleo y luego partido en dos tareas, una por núcleo. Se mide con
// esp_timer_get_time() y se imprime tiempo, aceleración y Amdahl.
#include <Arduino.h>
#include <esp_timer.h>
#include <math.h>

constexpr int NUCLEOS = portNUM_PROCESSORS;  // 1 o 2 según el chip
constexpr int REPETICIONES = 5;  // se toma la mediana de 5 medidas
constexpr UBaseType_t PRIORIDAD = 5;  // por encima de loop() (1)

// ---------------- Trabajo 1: conjunto de Mandelbrot ----------------
constexpr int ANCHO = 160, ALTO = 120, ITER_MAX = 200;

// Iteraciones hasta que |z| > 2; su suma sirve de control.
static uint32_t mandelPunto(float cx, float cy) {
  float x = 0, y = 0;
  uint32_t n = 0;
  while (n < ITER_MAX && x * x + y * y < 4.0f) {
    float xt = x * x - y * y + cx;
    y = 2.0f * x * y + cy;
    x = xt;
    n++;
  }
  return n;
}

static uint32_t mandelFila(int f) {
  // Ventana asimétrica: las primeras filas cuestan mucho más.
  float cy = -0.2f + 1.4f * f / ALTO;
  uint32_t suma = 0;
  for (int c = 0; c < ANCHO; c++) {
    suma += mandelPunto(-2.2f + 3.0f * c / ANCHO, cy);
  }
  return suma;
}

// Reparto en bloques: la parte 0 hace la mitad de arriba, etc.
static uint32_t mandelBloques(int parte, int partes) {
  uint32_t suma = 0;
  int desde = ALTO * parte / partes;
  int hasta = ALTO * (parte + 1) / partes;
  for (int f = desde; f < hasta; f++) suma += mandelFila(f);
  return suma;
}

// Reparto intercalado: filas parte, parte + partes, ...
static uint32_t mandelIntercalado(int parte, int partes) {
  uint32_t suma = 0;
  for (int f = parte; f < ALTO; f += partes) suma += mandelFila(f);
  return suma;
}

// ---------------- Trabajo 2: criba segmentada ----------------------
constexpr uint32_t LIMITE = 2000000;  // primos menores que 2·10⁶
constexpr uint32_t RAIZ = 1415;       // > √LIMITE
constexpr uint32_t SEGMENTO = 8192;   // bytes por segmento
static uint16_t primosBase[256];
static int nBase = 0;

// Parte serie: primos menores que RAIZ con la criba clásica.
static void prepararCriba() {
  static bool compuesto[RAIZ];
  memset(compuesto, 0, sizeof compuesto);
  nBase = 0;
  for (uint32_t i = 2; i < RAIZ; i++) {
    if (compuesto[i]) continue;
    primosBase[nBase++] = i;
    for (uint32_t j = i * i; j < RAIZ; j += i) compuesto[j] = true;
  }
}

// Cuenta los primos de [desde, hasta) por segmentos de 8 KB.
static uint32_t cribaParte(int parte, int partes) {
  uint32_t desde = LIMITE / partes * parte;
  uint32_t hasta = desde + LIMITE / partes;
  if (parte == partes - 1) hasta = LIMITE;  // el resto, al último
  uint8_t* seg = static_cast<uint8_t*>(malloc(SEGMENTO));
  uint32_t cuenta = 0;
  for (uint32_t lo = desde; lo < hasta; lo += SEGMENTO) {
    uint32_t hi = min(lo + SEGMENTO, hasta);
    memset(seg, 1, hi - lo);
    for (int k = 0; k < nBase; k++) {
      uint32_t p = primosBase[k];
      if (p * p >= hi) break;
      uint32_t j = max<uint32_t>(p * p, (lo + p - 1) / p * p);
      for (; j < hi; j += p) seg[j - lo] = 0;
    }
    uint32_t n0 = max<uint32_t>(lo, 2);  // ni 0 ni 1 son primos
    for (uint32_t n = n0; n < hi; n++) cuenta += seg[n - lo];
  }
  free(seg);
  return cuenta;
}

// ---------------- Trabajo 3: muchas FFT de 1024 puntos -------------
constexpr int NFFT = 1024, BLOQUES = 128;
static float cosT[NFFT / 2], senT[NFFT / 2];

// Parte serie: tabla de factores de giro (twiddle).
static void prepararFft() {
  for (int k = 0; k < NFFT / 2; k++) {
    cosT[k] = cosf(2 * PI * k / NFFT);
    senT[k] = -sinf(2 * PI * k / NFFT);
  }
}

// FFT radix-2 iterativa, in situ, de NFFT puntos complejos.
static void fft(float* re, float* im) {
  for (int i = 1, j = 0; i < NFFT; i++) {  // permutación bit-reverse
    int bit = NFFT >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) {
      std::swap(re[i], re[j]);
      std::swap(im[i], im[j]);
    }
  }
  for (int largo = 2; largo <= NFFT; largo <<= 1) {
    int paso = NFFT / largo;
    for (int i = 0; i < NFFT; i += largo) {
      for (int k = 0; k < largo / 2; k++) {
        float wr = cosT[k * paso], wi = senT[k * paso];
        int a = i + k, b = a + largo / 2;
        float tr = re[b] * wr - im[b] * wi;
        float ti = re[b] * wi + im[b] * wr;
        re[b] = re[a] - tr;
        im[b] = im[a] - ti;
        re[a] += tr;
        im[a] += ti;
      }
    }
  }
}

// Cada bloque es un seno de frecuencia conocida; se suma el pico.
static uint32_t fftParte(int parte, int partes) {
  float* re = static_cast<float*>(malloc(2 * NFFT * sizeof(float)));
  float* im = re + NFFT;
  uint32_t suma = 0;
  for (int b = parte; b < BLOQUES; b += partes) {
    int f = 5 + b % 100;  // frecuencia en bins
    for (int i = 0; i < NFFT; i++) {
      re[i] = sinf(2 * PI * f * i / NFFT);
      im[i] = 0;
    }
    fft(re, im);
    int pico = 1;
    for (int k = 2; k < NFFT / 2; k++) {
      if (re[k] * re[k] + im[k] * im[k] >
          re[pico] * re[pico] + im[pico] * im[pico]) pico = k;
    }
    suma += pico;  // debe valer f
  }
  free(re);
  return suma;
}

// ---------------- Lanzador de tareas y medida ----------------------
struct Encargo {
  uint32_t (*fn)(int, int);
  int parte, partes;
  uint32_t resultado;
};
static SemaphoreHandle_t hecho;  // semáforo contador: una cuenta/tarea

static void tareaTrozo(void* arg) {
  auto* e = static_cast<Encargo*>(arg);
  e->resultado = e->fn(e->parte, e->partes);
  xSemaphoreGive(hecho);
  vTaskDelete(nullptr);
}

// Ejecuta 'prep' (serie) y luego fn en 'partes' tareas, la i en el
// núcleo i. Devuelve µs; deja la suma de control y el tiempo serie.
static int64_t ejecutar(void (*prep)(), uint32_t (*fn)(int, int),
                        int partes, uint32_t& control,
                        int64_t& tSerie) {
  Encargo e[2];
  int64_t t0 = esp_timer_get_time();
  if (prep) prep();
  tSerie = esp_timer_get_time() - t0;
  for (int i = 0; i < partes; i++) {
    e[i] = {fn, i, partes, 0};
    BaseType_t nucleo = partes == 1 ? xPortGetCoreID() : i;
    xTaskCreatePinnedToCore(tareaTrozo, "trozo", 4096, &e[i],
                            PRIORIDAD, nullptr, nucleo);
  }
  for (int i = 0; i < partes; i++) xSemaphoreTake(hecho, portMAX_DELAY);
  int64_t t = esp_timer_get_time() - t0;
  control = 0;
  for (int i = 0; i < partes; i++) control += e[i].resultado;
  return t;
}

static int64_t mediana(int64_t* v, int n) {
  std::sort(v, v + n);
  return v[n / 2];
}

// Mide un trabajo con 1 y con 2 núcleos e imprime una fila.
static void medir(const char* nombre, void (*prep)(),
                  uint32_t (*fn)(int, int)) {
  int64_t t1[REPETICIONES], t2[REPETICIONES], serie[REPETICIONES];
  uint32_t c1 = 0, c2 = 0;
  for (int r = 0; r < REPETICIONES; r++) {
    t1[r] = ejecutar(prep, fn, 1, c1, serie[r]);
  }
  int64_t T1 = mediana(t1, REPETICIONES);
  int64_t S = mediana(serie, REPETICIONES);
  double p = 1.0 - double(S) / double(T1);  // fracción paralela
  double amdahl = 1.0 / ((1.0 - p) + p / 2.0);
  if (NUCLEOS < 2) {
    Serial.printf("%-14s %8.1f %8s %6s %5.3f %6.2f %6s  %lu\n", nombre,
                  T1 / 1000.0, "-", "-", p, amdahl, "-",
                  (unsigned long)c1);
    return;
  }
  int64_t s2;
  for (int r = 0; r < REPETICIONES; r++) {
    t2[r] = ejecutar(prep, fn, 2, c2, s2);
  }
  int64_t T2 = mediana(t2, REPETICIONES);
  double acel = double(T1) / double(T2);
  Serial.printf("%-14s %8.1f %8.1f %6.2f %5.3f %6.2f %5.0f%%  %s\n",
                nombre, T1 / 1000.0, T2 / 1000.0, acel, p, amdahl,
                100.0 * acel / 2.0, c1 == c2 ? "ok" : "DISTINTO");
}

void setup() {
  Serial.begin(115200);
  delay(1500);  // tiempo para abrir el monitor serie
  hecho = xSemaphoreCreateCounting(2, 0);
  Serial.printf("\n%s, %d núcleo(s) a %lu MHz; loop() en núcleo %d\n",
                ESP.getChipModel(), NUCLEOS,
                (unsigned long)getCpuFrequencyMhz(), xPortGetCoreID());
  Serial.println("Trabajo         T1 (ms)  T2 (ms)  Acel.     p "
                 "Amdahl  Efic.  Control");
  medir("mandel-bloques", nullptr, mandelBloques);
  medir("mandel-alterno", nullptr, mandelIntercalado);
  medir("criba", prepararCriba, cribaParte);
  medir("fft", prepararFft, fftParte);
  Serial.println("Primos < 2·10⁶ esperados: 148933");
}

void loop() {
  delay(1000);  // todo el trabajo se hace una vez, en setup()
}
