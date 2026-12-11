// Capítulo 8, caso 3 — Pipeline productor-consumidor entre núcleos.
// Sensor (simulado) → filtro FIR → envío (trama con CRC-32). Los
// bloques viajan por colas de punteros; el filtro deja un texto de
// longitud variable en un ring buffer. Se mide el caudal en bloques/s
// con las tres etapas en un núcleo y repartidas en dos.
#include <Arduino.h>
#include <esp_timer.h>
#include <freertos/ringbuf.h>

constexpr int NUCLEOS = portNUM_PROCESSORS;
constexpr int N = 256;          // muestras por bloque
constexpr int TAPS = 48;        // coeficientes del filtro FIR
constexpr int BUFERES = 6;      // bloques en circulación
constexpr uint32_t DURACION_MS = 3000;  // por configuración

struct Bloque {
  uint32_t numero;
  int16_t crudo[N];
  float filtrado[N];
};
static Bloque bloques[BUFERES];
static QueueHandle_t libres, llenos;   // colas de punteros a Bloque
static RingbufHandle_t textos;         // mensajes del filtro al envío
static float coef[TAPS];
static volatile bool enMarcha = false;
static volatile uint32_t enviados = 0, bytesEnviados = 0;

// ---------------- Etapa 1: el «sensor» -----------------------------
static uint32_t semilla = 12345;
static int16_t ruido() {  // generador congruencial: rápido y fijo
  semilla = semilla * 1664525u + 1013904223u;
  return int16_t(semilla >> 22) - 512;
}

static void producir(Bloque* b, uint32_t numero) {
  b->numero = numero;
  for (int i = 0; i < N; i++) {
    float fase = 2 * PI * 0.03f * (numero * N + i);
    b->crudo[i] = int16_t(8000 * sinf(fase)) + ruido();
  }
}

// ---------------- Etapa 2: filtro FIR y resumen en texto -----------
static size_t filtrar(Bloque* b, char* texto, size_t cap) {
  float rms = 0, maxv = -1e9f;
  for (int i = 0; i < N; i++) {
    float acc = 0;
    for (int k = 0; k < TAPS; k++) {
      int j = i - k;
      acc += coef[k] * (j >= 0 ? b->crudo[j] : 0);
    }
    b->filtrado[i] = acc;
    rms += acc * acc;
    maxv = max(maxv, acc);
  }
  rms = sqrtf(rms / N);
  int n = snprintf(texto, cap, "b=%lu rms=%.1f max=%.1f d=",
                   (unsigned long)b->numero, rms, maxv);
  for (int i = 0; i < N && n < int(cap) - 6; i += 16) {
    n += snprintf(texto + n, cap - n, "%d,", int(b->filtrado[i]));
  }
  return n + 1;  // con el '\0'
}

// ---------------- Etapa 3: trama con CRC-32 bit a bit --------------
static uint32_t crc32(const uint8_t* d, size_t n) {
  uint32_t c = 0xFFFFFFFF;
  for (size_t i = 0; i < n; i++) {
    c ^= d[i];
    for (int b = 0; b < 8; b++) c = (c >> 1) ^ (0xEDB88320 & -(c & 1));
  }
  return ~c;
}

// Envío simulado: el coste de una pila de red se imita repitiendo
// el CRC 8 veces; el capítulo 40 lo cambia por un envío MQTT real.
static void enviar(const char* texto, size_t n) {
  volatile uint32_t crc = 0;
  for (int r = 0; r < 8; r++) crc = crc32((const uint8_t*)texto, n);
  bytesEnviados = bytesEnviados + n + 4;  // texto + CRC
}

// ---------------- Las tres tareas ----------------------------------
static void tareaSensor(void*) {
  uint32_t numero = 0;
  for (;;) {
    Bloque* b;
    xQueueReceive(libres, &b, portMAX_DELAY);  // espera hueco
    producir(b, numero++);
    xQueueSend(llenos, &b, portMAX_DELAY);
  }
}

static void tareaFiltro(void*) {
  char texto[200];
  for (;;) {
    Bloque* b;
    xQueueReceive(llenos, &b, portMAX_DELAY);
    size_t n = filtrar(b, texto, sizeof texto);
    xQueueSend(libres, &b, portMAX_DELAY);  // devuelve el búfer
    xRingbufferSend(textos, texto, n, portMAX_DELAY);
  }
}

static void tareaEnvio(void*) {
  for (;;) {
    size_t n;
    char* t = (char*)xRingbufferReceive(textos, &n, portMAX_DELAY);
    enviar(t, n);
    vRingbufferReturnItem(textos, t);  // libera el hueco
    if (enMarcha) enviados = enviados + 1;
  }
}

// ---------------- Medidas -----------------------------------------
// Tiempo medio (µs) de cada etapa por separado, en este núcleo.
static void medirEtapas(double& tS, double& tF, double& tE) {
  char texto[200];
  size_t n = 0;
  constexpr int R = 50;
  int64_t t0 = esp_timer_get_time();
  for (int r = 0; r < R; r++) producir(&bloques[0], r);
  int64_t t1 = esp_timer_get_time();
  for (int r = 0; r < R; r++) n = filtrar(&bloques[0], texto, 200);
  int64_t t2 = esp_timer_get_time();
  for (int r = 0; r < R; r++) enviar(texto, n);
  int64_t t3 = esp_timer_get_time();
  tS = double(t1 - t0) / R;
  tF = double(t2 - t1) / R;
  tE = double(t3 - t2) / R;
}

// Crea las tres tareas en los núcleos dados y cuenta bloques/s.
static double caudal(BaseType_t nS, BaseType_t nF, BaseType_t nE) {
  libres = xQueueCreate(BUFERES, sizeof(Bloque*));
  llenos = xQueueCreate(BUFERES, sizeof(Bloque*));
  textos = xRingbufferCreate(2048, RINGBUF_TYPE_NOSPLIT);
  for (int i = 0; i < BUFERES; i++) {
    Bloque* b = &bloques[i];
    xQueueSend(libres, &b, 0);
  }
  TaskHandle_t h[3];
  xTaskCreatePinnedToCore(tareaSensor, "sensor", 4096, nullptr, 5,
                          &h[0], nS);
  xTaskCreatePinnedToCore(tareaFiltro, "filtro", 4096, nullptr, 5,
                          &h[1], nF);
  xTaskCreatePinnedToCore(tareaEnvio, "envio", 4096, nullptr, 5,
                          &h[2], nE);
  delay(300);  // régimen permanente
  enviados = 0;
  enMarcha = true;
  int64_t t0 = esp_timer_get_time();
  delay(DURACION_MS);
  uint32_t cuenta = enviados;
  double s = (esp_timer_get_time() - t0) / 1e6;
  enMarcha = false;
  for (auto t : h) vTaskDelete(t);
  vQueueDelete(libres);
  vQueueDelete(llenos);
  vRingbufferDelete(textos);
  return cuenta / s;
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  for (int k = 0; k < TAPS; k++) {  // paso bajo con ventana de Hann
    coef[k] = (1 - cosf(2 * PI * k / (TAPS - 1))) / TAPS;
  }
  double tS, tF, tE;
  medirEtapas(tS, tF, tE);
  Serial.printf("\n%s, %d núcleo(s)\n", ESP.getChipModel(), NUCLEOS);
  Serial.printf("Etapas (µs/bloque): sensor %.0f, filtro %.0f, "
                "envío %.0f\n", tS, tF, tE);
  double pred1 = 1e6 / (tS + tF + tE);
  double pred2 = 1e6 / max(tS + tE, tF);
  Serial.println("Configuración             previsto   medido"
                 "  (bloques/s)");
  double c1 = caudal(NUCLEOS - 1, NUCLEOS - 1, NUCLEOS - 1);
  Serial.printf("1 núcleo (todo en %d)       %8.1f %8.1f\n",
                NUCLEOS - 1, pred1, c1);
  if (NUCLEOS > 1) {
    double c2 = caudal(0, 1, 0);
    Serial.printf("2 núcleos (filtro en 1)    %8.1f %8.1f\n", pred2,
                  c2);
    Serial.printf("Aceleración medida %.2f; muestras/s %.0f\n",
                  c2 / c1, c2 * N);
  }
}

void loop() {
  delay(1000);
}
