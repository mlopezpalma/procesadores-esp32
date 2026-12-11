// Capítulo 8, caso 4 — Interfaz fluida y fusión de sensores.
// Una tarea dibuja un horizonte artificial en un framebuffer RGB565
// en memoria (lo que haría LVGL antes de mandarlo a la pantalla) y
// otra fusiona una IMU simulada a 1 kHz con el filtro de Madgwick.
// Se comparan tres montajes: todo en loop(), dos tareas en un núcleo
// y dos tareas en dos núcleos. Se mide fotogramas/s y el jitter.
#include <Arduino.h>
#include <esp_timer.h>

constexpr int NUCLEOS = portNUM_PROCESSORS;
constexpr int ANCHO = 240, ALTO = 135;  // como una TFT ST7789 pequeña
constexpr float DT = 0.001f;            // 1 kHz de fusión
constexpr uint32_t DURACION_MS = 3000;

static uint16_t* lienzo;    // donde se dibuja
static uint16_t* pantalla;  // copia que «se envía» a la TFT

// Orientación compartida entre núcleos, protegida con un spinlock.
static portMUX_TYPE cerrojo = portMUX_INITIALIZER_UNLOCKED;
static float balanceo = 0, cabeceo = 0;  // grados

// ---------------- Fusión: IMU simulada + Madgwick ------------------
static float q0 = 1, q1 = 0, q2 = 0, q3 = 0;  // cuaternión

static void madgwick(float gx, float gy, float gz, float ax, float ay,
                     float az) {
  constexpr float BETA = 0.1f;
  float qd0 = 0.5f * (-q1 * gx - q2 * gy - q3 * gz);
  float qd1 = 0.5f * (q0 * gx + q2 * gz - q3 * gy);
  float qd2 = 0.5f * (q0 * gy - q1 * gz + q3 * gx);
  float qd3 = 0.5f * (q0 * gz + q1 * gy - q2 * gx);
  float n = sqrtf(ax * ax + ay * ay + az * az);
  ax /= n; ay /= n; az /= n;
  // Gradiente del error entre la gravedad medida y la estimada.
  float f1 = 2 * (q1 * q3 - q0 * q2) - ax;
  float f2 = 2 * (q0 * q1 + q2 * q3) - ay;
  float f3 = 1 - 2 * (q1 * q1 + q2 * q2) - az;
  float s0 = -2 * q2 * f1 + 2 * q1 * f2;
  float s1 = 2 * q3 * f1 + 2 * q0 * f2 - 4 * q1 * f3;
  float s2 = -2 * q0 * f1 + 2 * q3 * f2 - 4 * q2 * f3;
  float s3 = 2 * q1 * f1 + 2 * q2 * f2;
  n = sqrtf(s0 * s0 + s1 * s1 + s2 * s2 + s3 * s3) + 1e-9f;
  q0 += (qd0 - BETA * s0 / n) * DT;
  q1 += (qd1 - BETA * s1 / n) * DT;
  q2 += (qd2 - BETA * s2 / n) * DT;
  q3 += (qd3 - BETA * s3 / n) * DT;
  n = sqrtf(q0 * q0 + q1 * q1 + q2 * q2 + q3 * q3);
  q0 /= n; q1 /= n; q2 /= n; q3 /= n;
}

// Un paso de fusión: «lee» la IMU (un balanceo de 0,5 Hz) y filtra.
static void pasoFusion(uint32_t k) {
  float t = k * DT;
  float ang = 0.5f * sinf(2 * PI * 0.5f * t);           // rad
  float w = 0.5f * 2 * PI * 0.5f * cosf(2 * PI * 0.5f * t);
  madgwick(w, 0, 0, 0, sinf(ang), cosf(ang));
  float r = atan2f(2 * (q0 * q1 + q2 * q3),
                   1 - 2 * (q1 * q1 + q2 * q2)) * 57.2958f;
  float c = asinf(2 * (q0 * q2 - q3 * q1)) * 57.2958f;
  taskENTER_CRITICAL(&cerrojo);
  balanceo = r;
  cabeceo = c;
  taskEXIT_CRITICAL(&cerrojo);
}

// ---------------- Dibujo: horizonte artificial ---------------------
static void dibujarFotograma() {
  taskENTER_CRITICAL(&cerrojo);
  float r = balanceo, c = cabeceo;
  taskEXIT_CRITICAL(&cerrojo);
  float pend = tanf(r / 57.2958f);
  float centro = ALTO / 2 + c * 2;
  for (int y = 0; y < ALTO; y++) {     // cielo y tierra por píxel
    for (int x = 0; x < ANCHO; x++) {
      float linea = centro + pend * (x - ANCHO / 2);
      lienzo[y * ANCHO + x] = y < linea ? 0x5D1F : 0x9A60;
    }
  }
  for (int g = -30; g <= 30; g += 10) {  // escala de cabeceo
    int y = int(centro - g * 2);
    if (y < 0 || y >= ALTO) continue;
    for (int x = ANCHO / 2 - 20; x < ANCHO / 2 + 20; x++) {
      lienzo[y * ANCHO + x] = 0xFFFF;
    }
  }
  memcpy(pantalla, lienzo, ANCHO * ALTO * 2);  // «envío» a la TFT
}

// ---------------- Medidas -----------------------------------------
struct Jitter {
  int64_t previo = 0, peor = 0;  // peor desviación respecto a 1 ms
  uint32_t pasos = 0, tarde = 0;
  void anotar() {
    int64_t ahora = esp_timer_get_time();
    if (previo) {
      int64_t d = llabs(ahora - previo - 1000);
      peor = max(peor, d);
      if (d > 500) tarde++;
    }
    previo = ahora;
    pasos++;
  }
};
static Jitter jit;
static volatile bool enMarcha = false;
static volatile uint32_t fotogramas = 0;

static void tareaFusion(void*) {
  TickType_t ultimo = xTaskGetTickCount();
  for (;;) {
    vTaskDelayUntil(&ultimo, 1);  // 1 tick = 1 ms
    if (!enMarcha) continue;
    jit.anotar();
    pasoFusion(jit.pasos);
  }
}

static void tareaDibujo(void*) {
  for (;;) {
    if (!enMarcha) {
      vTaskDelay(1);
      continue;
    }
    dibujarFotograma();
    fotogramas = fotogramas + 1;
  }
}

static void imprimir(const char* nombre) {
  Serial.printf("%-26s %6.1f %7lu %8lld %6lu\n", nombre,
                fotogramas * 1000.0 / DURACION_MS,
                (unsigned long)jit.pasos, jit.peor,
                (unsigned long)jit.tarde);
}

// Montaje A: todo seguido en loop(); la fusión se pone al día
// después de cada fotograma.
static void montajeSecuencial() {
  jit = Jitter();
  fotogramas = 0;
  int64_t fin = esp_timer_get_time() + DURACION_MS * 1000LL;
  int64_t siguiente = esp_timer_get_time();
  while (esp_timer_get_time() < fin) {
    dibujarFotograma();
    fotogramas = fotogramas + 1;
    while (esp_timer_get_time() >= siguiente) {
      jit.anotar();
      pasoFusion(jit.pasos);
      siguiente += 1000;
    }
  }
  imprimir("A: todo en loop()");
}

// Montajes B y C: dos tareas; la fusión con más prioridad.
static void montajeTareas(const char* nombre, BaseType_t nFusion,
                          BaseType_t nDibujo) {
  TaskHandle_t hF, hD;
  jit = Jitter();
  fotogramas = 0;
  xTaskCreatePinnedToCore(tareaFusion, "fusion", 4096, nullptr, 10,
                          &hF, nFusion);
  xTaskCreatePinnedToCore(tareaDibujo, "dibujo", 4096, nullptr, 3,
                          &hD, nDibujo);
  enMarcha = true;
  delay(DURACION_MS);
  enMarcha = false;
  vTaskDelete(hF);
  vTaskDelete(hD);
  imprimir(nombre);
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  lienzo = (uint16_t*)malloc(ANCHO * ALTO * 2);
  pantalla = (uint16_t*)malloc(ANCHO * ALTO * 2);
  int64_t t0 = esp_timer_get_time();
  for (int i = 0; i < 1000; i++) pasoFusion(i);
  int64_t t1 = esp_timer_get_time();
  dibujarFotograma();
  int64_t t2 = esp_timer_get_time();
  Serial.printf("\n%s, %d núcleo(s)\n", ESP.getChipModel(), NUCLEOS);
  Serial.printf("Coste: fusión %.1f µs/paso, fotograma %.2f ms\n",
                (t1 - t0) / 1000.0, (t2 - t1) / 1000.0);
  Serial.println("Montaje                       fps   pasos"
                 "  peor(µs)  tarde");
  montajeSecuencial();
  int n = NUCLEOS - 1;  // núcleo de loop(): 1 en ESP32/S3, 0 en C3/C6
  montajeTareas("B: 2 tareas, 1 núcleo", n, n);
  if (NUCLEOS > 1) montajeTareas("C: fusión 1, dibujo 0", 1, 0);
}

void loop() {
  delay(1000);
}
