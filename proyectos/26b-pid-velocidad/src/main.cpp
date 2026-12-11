// Capítulo 26 — Lazo PI(D) de velocidad a 1 kHz con telemetría.
// Un temporizador hardware despierta cada 1 ms a la tarea del lazo
// (núcleo 1 en ESP32 y S3): lee el encoder, calcula la velocidad por
// diferencia sobre 10 ms, ejecuta el PID y fija el ciclo del puente H.
// La tarea de comunicaciones (núcleo 0) atiende las órdenes y manda
// las muestras por serie. Órdenes (una por línea):
//   r 10      referencia en rad/s del eje de salida
//   kp 0.6    ki 40    kd 0    aw 1    ganancias y anti-windup
//   e 10      escalón registrado: 0,1 s a 0 y 0,9 s a 10 rad/s
#include <Arduino.h>
#include <esp_timer.h>
#include "encoder.h"
#include "pid.h"
#include "puente_h.h"

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_IN1 = 18, PIN_IN2 = 19;  // puente H
constexpr int PIN_A = 32, PIN_B = 33;      // encoder
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_IN1 = 10, PIN_IN2 = 11;
constexpr int PIN_A = 1, PIN_B = 0;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_IN1 = 18, PIN_IN2 = 19;
constexpr int PIN_A = 6, PIN_B = 7;
#else  // ESP32-S3
constexpr int PIN_IN1 = 4, PIN_IN2 = 5;
constexpr int PIN_A = 6, PIN_B = 7;
#endif

constexpr int CUENTAS_VUELTA = 1320;   // 11 × 4 × 30 (hipótesis)
constexpr uint32_t PERIODO_US = 1000;  // lazo a 1 kHz
constexpr float DT = PERIODO_US * 1e-6f;
constexpr int VENTANA = 10;            // velocidad sobre 10 periodos
constexpr float V_BUS = 12.0f;         // tensión del puente, V
constexpr int MUESTRAS_ESCALON = 1000, ANTES_ESCALON = 100;
constexpr BaseType_t NUCLEO_LAZO = portNUM_PROCESSORS > 1 ? 1 : 0;
constexpr BaseType_t NUCLEO_COM = 0;

struct Muestra {        // una línea de telemetría
  uint16_t n;           // número de muestra del escalón
  float ref, w, u;      // rad/s, rad/s y V
  uint16_t calculoUs;   // tiempo de cálculo del lazo
};

struct Consigna {       // lo que la otra tarea puede cambiar
  float ref = 0, kp = 0.6f, ki = 40, kd = 0, tf = 0.005f;
  bool antiWindup = true;
  float escalon = 0;    // valor del escalón pedido (0 = ninguno)
};

portMUX_TYPE cerrojo = portMUX_INITIALIZER_UNLOCKED;
Consigna consigna;
QueueHandle_t cola;
TaskHandle_t tareaLazo = nullptr;
EncoderPcnt encoder;
PuenteH puente;

void IRAM_ATTR tic() {  // ISR del temporizador: solo despierta
  BaseType_t despertar = pdFALSE;
  vTaskNotifyGiveFromISR(tareaLazo, &despertar);
  portYIELD_FROM_ISR(despertar);
}

void lazo(void*) {
  // La ISR se instala en el núcleo que llama a timerBegin().
  hw_timer_t* t = timerBegin(1000000);  // tick de 1 µs
  timerAttachInterrupt(t, tic);
  timerAlarm(t, PERIODO_US, true, 0);
  Pid pid;
  pid.dt = DT;
  pid.uMin = -V_BUS;
  pid.uMax = V_BUS;
  int historia[VENTANA + 1] = {};
  int k = 0, n = -1;  // n >= 0: registrando un escalón
  float refEscalon = 0;
  for (;;) {
    ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    const int64_t t0 = esp_timer_get_time();
    // 1. Medida: velocidad por diferencia sobre VENTANA periodos.
    const int c = encoder.cuentas();
    historia[k] = c;
    k = (k + 1) % (VENTANA + 1);  // ahora apunta a la más antigua
    const float w = (c - historia[k]) * TWO_PI /
                    (CUENTAS_VUELTA * VENTANA * DT);
    // 2. Copia de la consigna (la cambia la otra tarea).
    portENTER_CRITICAL(&cerrojo);
    Consigna cs = consigna;
    consigna.escalon = 0;
    portEXIT_CRITICAL(&cerrojo);
    pid.kp = cs.kp; pid.ki = cs.ki; pid.kd = cs.kd; pid.tf = cs.tf;
    pid.antiWindup = cs.antiWindup;
    if (cs.escalon != 0) { n = 0; refEscalon = cs.escalon; }
    float ref = cs.ref;
    if (n >= 0) ref = n < ANTES_ESCALON ? 0 : refEscalon;
    // 3. Control y actuación.
    const float u = pid.actualizar(ref, w);
    puente.fijar(u / V_BUS);
    // 4. Telemetría sin esperar: si la cola está llena, se pierde.
    const auto calculo = uint16_t(esp_timer_get_time() - t0);
    if (n >= 0) {
      Muestra m = {uint16_t(n), ref, w, u, calculo};
      xQueueSend(cola, &m, 0);
      if (++n == MUESTRAS_ESCALON) {
        n = -1;
        portENTER_CRITICAL(&cerrojo);
        consigna.ref = refEscalon;  // se queda en el valor final
        portEXIT_CRITICAL(&cerrojo);
      }
    }
  }
}

// Interpreta una orden «clave valor» y la copia a la consigna.
void orden(const String& linea) {
  const int esp = linea.indexOf(' ');
  if (esp < 0) return;
  const String clave = linea.substring(0, esp);
  const float v = linea.substring(esp + 1).toFloat();
  portENTER_CRITICAL(&cerrojo);
  if (clave == "r") consigna.ref = v;
  else if (clave == "kp") consigna.kp = v;
  else if (clave == "ki") consigna.ki = v;
  else if (clave == "kd") consigna.kd = v;
  else if (clave == "tf") consigna.tf = v;
  else if (clave == "aw") consigna.antiWindup = v != 0;
  else if (clave == "e") consigna.escalon = v;
  const Consigna cs = consigna;
  portEXIT_CRITICAL(&cerrojo);
  if (clave == "e") {
    Serial.printf("# escalon %.3f kp=%.4f ki=%.4f kd=%.5f tf=%.4f "
                  "aw=%d dt_ms=%.1f ventana=%d\n", v, cs.kp, cs.ki,
                  cs.kd, cs.tf, cs.antiWindup, DT * 1e3, VENTANA);
    Serial.println("n,ref,w,u,calculo_us");
  }
}

void comunicaciones(void*) {
  String linea;
  Muestra m;
  for (;;) {
    while (Serial.available()) {
      const char ch = Serial.read();
      if (ch == '\n') { linea.trim(); orden(linea); linea = ""; }
      else linea += ch;
    }
    // Vacía la cola: una línea CSV por muestra.
    while (xQueueReceive(cola, &m, pdMS_TO_TICKS(5)) == pdTRUE) {
      Serial.printf("%u,%.3f,%.4f,%.3f,%u\n", m.n, m.ref, m.w, m.u,
                    m.calculoUs);
      if (m.n == MUESTRAS_ESCALON - 1) Serial.println("# fin");
    }
  }
}

void setup() {
  Serial.begin(921600);
  delay(1500);
  encoder.iniciar(PIN_A, PIN_B, 1000);
  puente.iniciar(PIN_IN1, PIN_IN2, 20000);
  cola = xQueueCreate(512, sizeof(Muestra));
  xTaskCreatePinnedToCore(comunicaciones, "com", 4096, nullptr, 5,
                          nullptr, NUCLEO_COM);
  xTaskCreatePinnedToCore(lazo, "lazo", 4096, nullptr,
                          configMAX_PRIORITIES - 2, &tareaLazo,
                          NUCLEO_LAZO);
  Serial.printf("Lazo en el núcleo %d, comunicaciones en el %d\n",
                (int)NUCLEO_LAZO, (int)NUCLEO_COM);
}

void loop() { vTaskDelete(nullptr); }  // todo va en las tareas
