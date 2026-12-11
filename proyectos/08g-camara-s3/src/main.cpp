// Capítulo 8, caso 7 — Cámara: captura en un núcleo y compresión
// JPEG con envío por trozos en el otro. La cámara se simula: una
// tarea pinta fotogramas QVGA en escala de grises (una escena que se
// mueve, con ruido). La compresión es la real del componente
// esp32-camera (fmt2jpg_cb); el «envío» recibe los trozos de JPEG
// como los recibiría un servidor HTTP de streaming (capítulo 39).
#include <Arduino.h>
#include <esp_timer.h>
#include "img_converters.h"

constexpr int NUCLEOS = portNUM_PROCESSORS;
constexpr int ANCHO = 320, ALTO = 240;  // QVGA
constexpr int CALIDAD = 60;             // calidad JPEG (0–100)
constexpr int FOTOGRAMAS = 60;          // por medida

static uint8_t* marcos[2];             // doble búfer
static QueueHandle_t libres, listos;   // índices de marco
static SemaphoreHandle_t fin;
static volatile uint32_t bytesJpeg = 0;

// «Captura»: un círculo que se desplaza sobre un degradado, con ruido.
static void capturar(uint8_t* m, int k) {
  uint32_t semilla = k * 2654435761u;
  int cx = (k * 7) % ANCHO, cy = ALTO / 2;
  for (int y = 0; y < ALTO; y++) {
    for (int x = 0; x < ANCHO; x++) {
      semilla = semilla * 1664525u + 1013904223u;
      int dx = x - cx, dy = y - cy;
      int v = dx * dx + dy * dy < 1600 ? 230 : (x + y) / 3;
      m[y * ANCHO + x] = uint8_t(v + (semilla >> 29));
    }
  }
}

// El codificador entrega el JPEG por trozos: aquí se «envían».
static size_t enviarTrozo(void* arg, size_t indice, const void* datos,
                          size_t largo) {
  bytesJpeg = bytesJpeg + largo;
  return largo;  // bytes aceptados; 0 abortaría la compresión
}

static void comprimir(uint8_t* m) {
  fmt2jpg_cb(m, ANCHO * ALTO, ANCHO, ALTO, PIXFORMAT_GRAYSCALE,
             CALIDAD, enviarTrozo, nullptr);
}

static void tareaCaptura(void*) {
  for (int k = 0; k < FOTOGRAMAS; k++) {
    int i;
    xQueueReceive(libres, &i, portMAX_DELAY);
    capturar(marcos[i], k);
    xQueueSend(listos, &i, portMAX_DELAY);
  }
  vTaskDelete(nullptr);
}

static void tareaCompresion(void*) {
  for (int k = 0; k < FOTOGRAMAS; k++) {
    int i;
    xQueueReceive(listos, &i, portMAX_DELAY);
    comprimir(marcos[i]);
    xQueueSend(libres, &i, portMAX_DELAY);
  }
  xSemaphoreGive(fin);
  vTaskDelete(nullptr);
}

// Devuelve fotogramas por segundo con cada tarea en su núcleo.
static double medir(BaseType_t nCaptura, BaseType_t nCompresion) {
  xQueueReset(libres);
  xQueueReset(listos);
  for (int i = 0; i < 2; i++) xQueueSend(libres, &i, 0);
  bytesJpeg = 0;
  int64_t t0 = esp_timer_get_time();
  xTaskCreatePinnedToCore(tareaCaptura, "captura", 4096, nullptr, 5,
                          nullptr, nCaptura);
  xTaskCreatePinnedToCore(tareaCompresion, "jpeg", 8192, nullptr, 5,
                          nullptr, nCompresion);
  xSemaphoreTake(fin, portMAX_DELAY);
  return FOTOGRAMAS * 1e6 / (esp_timer_get_time() - t0);
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  for (auto& m : marcos) m = (uint8_t*)malloc(ANCHO * ALTO);
  libres = xQueueCreate(2, sizeof(int));
  listos = xQueueCreate(2, sizeof(int));
  fin = xSemaphoreCreateBinary();
  int64_t t0 = esp_timer_get_time();
  capturar(marcos[0], 0);
  int64_t t1 = esp_timer_get_time();
  comprimir(marcos[0]);
  int64_t t2 = esp_timer_get_time();
  Serial.printf("\n%s, %d núcleo(s)\n", ESP.getChipModel(), NUCLEOS);
  Serial.printf("Captura %.1f ms, JPEG %.1f ms, %lu bytes/fotograma\n",
                (t1 - t0) / 1000.0, (t2 - t1) / 1000.0,
                (unsigned long)bytesJpeg);
  double f1 = medir(1, 1);
  Serial.printf("1 núcleo:  %5.1f fps\n", f1);
  if (NUCLEOS > 1) {
    double f2 = medir(0, 1);
    Serial.printf("2 núcleos: %5.1f fps (aceleración %.2f)\n", f2,
                  f2 / f1);
    Serial.printf("Caudal de JPEG: %.0f kB/s\n",
                  f2 * bytesJpeg / FOTOGRAMAS / 1000.0);
  }
}

void loop() {
  delay(1000);
}
