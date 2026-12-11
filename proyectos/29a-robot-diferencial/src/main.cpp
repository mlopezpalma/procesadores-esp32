// Capítulo 29, proyecto 29a — Robot diferencial con dos núcleos.
// Núcleo 1 (control, 200 Hz): lee los dos encoders, calcula la
// velocidad de cada rueda, ejecuta su PI y actualiza la odometría.
// Núcleo 0 (el resto): órdenes por serie, navegación por puntos a
// 20 Hz y telemetría a 10 Hz. En C6 y H2 (un núcleo) mandan las
// prioridades. Órdenes (una por línea):
//   v 0.2 0.5     v (m/s) y w (rad/s) del cuerpo
//   c 1           recorre un cuadrado de 1 m con pure pursuit
//   r x1 y1 x2 y2 …   ruta por puntos (m)
//   s             parar          0     parar y pose a cero
#include <Arduino.h>
#include "cinematica.h"
#include "encoder.h"
#include "persecucion.h"
#include "pid.h"
#include "puente_h.h"

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_I1 = 18, PIN_I2 = 19, PIN_D1 = 25, PIN_D2 = 26;
constexpr int ENC_IA = 32, ENC_IB = 33, ENC_DA = 4, ENC_DB = 23;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_I1 = 10, PIN_I2 = 11, PIN_D1 = 12, PIN_D2 = 13;
constexpr int ENC_IA = 1, ENC_IB = 0, ENC_DA = 4, ENC_DB = 5;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_I1 = 18, PIN_I2 = 19, PIN_D1 = 20, PIN_D2 = 21;
constexpr int ENC_IA = 6, ENC_IB = 7, ENC_DA = 2, ENC_DB = 3;
#else  // ESP32-S3
constexpr int PIN_I1 = 4, PIN_I2 = 5, PIN_D1 = 15, PIN_D2 = 16;
constexpr int ENC_IA = 6, ENC_IB = 7, ENC_DA = 17, ENC_DB = 18;
#endif

constexpr uint32_t PERIODO_US = 5000;  // control a 200 Hz
constexpr float DT = PERIODO_US * 1e-6f;
constexpr int VENTANA = 4;             // velocidad sobre 20 ms
constexpr float V_BUS = 12.0f;
constexpr BaseType_t NUCLEO_CONTROL = portNUM_PROCESSORS > 1 ? 1 : 0;
constexpr BaseType_t NUCLEO_RESTO = 0;

struct Compartido {      // lo que se cruzan las dos tareas
  float vRef = 0, wRef = 0;  // orden del cuerpo (la escribe «resto»)
  Pose pose;                 // odometría (la escribe «control»)
  float v = 0, w = 0;        // velocidades medidas del cuerpo
  bool ponerACero = false;
  uint32_t usMax = 0;        // peor tiempo de cálculo del lazo
};

portMUX_TYPE cerrojo = portMUX_INITIALIZER_UNLOCKED;
Compartido comp;
TaskHandle_t tareaControl = nullptr;
EncoderPcnt encI, encD;
PuenteH puenteI, puenteD;
Diferencial robot;
Persecucion ruta;

void IRAM_ATTR tic() {
  BaseType_t d = pdFALSE;
  vTaskNotifyGiveFromISR(tareaControl, &d);
  portYIELD_FROM_ISR(d);
}

void control(void*) {
  hw_timer_t* t = timerBegin(1000000);  // ISR en este núcleo
  timerAttachInterrupt(t, tic);
  timerAlarm(t, PERIODO_US, true, 0);
  Pid pidI, pidD;
  for (Pid* p : {&pidI, &pidD}) {   // sintonía para 200 Hz
    p->kp = 0.4f; p->ki = 15; p->dt = DT;
    p->uMin = -V_BUS; p->uMax = V_BUS;
  }
  Odometria odo;
  odo.rb = robot;
  int32_t histI[VENTANA + 1] = {}, histD[VENTANA + 1] = {};
  int32_t prevI = 0, prevD = 0;
  int k = 0;
  const float aRad = TWO_PI / (robot.cuentasVuelta * VENTANA * DT);
  for (;;) {
    ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    const int64_t t0 = esp_timer_get_time();
    // 1. Encoders. La rueda derecha gira al revés que la izquierda
    //    vista desde su motor: se cambia el signo de su cuenta.
    const int32_t cI = encI.cuentas(), cD = -encD.cuentas();
    histI[k] = cI;
    histD[k] = cD;
    k = (k + 1) % (VENTANA + 1);       // ahora apunta a la más vieja
    const float wI = (cI - histI[k]) * aRad;
    const float wD = (cD - histD[k]) * aRad;
    // 2. Odometría con las cuentas de este periodo
    odo.actualizar(cI - prevI, cD - prevD);
    prevI = cI;
    prevD = cD;
    // 3. Orden del cuerpo → referencia de cada rueda → PI
    portENTER_CRITICAL(&cerrojo);
    float v = comp.vRef, w = comp.wRef;
    if (comp.ponerACero) { odo.pose = Pose(); comp.ponerACero = false; }
    portEXIT_CRITICAL(&cerrojo);
    limitarRuedas(robot, v, w);
    float refI, refD;
    ruedasDesdeCuerpo(robot, v, w, refI, refD);
    puenteI.fijar(pidI.actualizar(refI, wI) / V_BUS);
    puenteD.fijar(-pidD.actualizar(refD, wD) / V_BUS);  // signo
    // 4. Publica el estado para la otra tarea
    const uint32_t us = esp_timer_get_time() - t0;
    portENTER_CRITICAL(&cerrojo);
    comp.pose = odo.pose;
    comp.v = robot.radio * (wD + wI) / 2;
    comp.w = robot.radio * (wD - wI) / robot.via;
    if (us > comp.usMax) comp.usMax = us;
    portEXIT_CRITICAL(&cerrojo);
  }
}

// Interpreta una orden de texto
void orden(String linea) {
  linea.trim();
  float n[2 * Persecucion::MAX_PUNTOS];
  int cuantos = 0;
  int i = linea.indexOf(' ');
  while (i > 0 && cuantos < 2 * Persecucion::MAX_PUNTOS) {
    const int j = linea.indexOf(' ', i + 1);
    n[cuantos++] = linea.substring(i + 1, j < 0 ? linea.length() : j)
                       .toFloat();
    i = j;
  }
  const char c = linea.length() ? linea[0] : ' ';
  if (c == 'v' && cuantos == 2) {
    ruta.cancelar();
    portENTER_CRITICAL(&cerrojo);
    comp.vRef = n[0]; comp.wRef = n[1];
    portEXIT_CRITICAL(&cerrojo);
  } else if (c == 'c' && cuantos == 1) {  // cuadrado de lado n[0]
    const float L = n[0];
    const float xs[] = {0, L, L, 0, 0}, ys[] = {0, 0, L, L, 0};
    ruta.fijarRuta(xs, ys, 5);
  } else if (c == 'r' && cuantos >= 4 && cuantos % 2 == 0) {
    float xs[Persecucion::MAX_PUNTOS], ys[Persecucion::MAX_PUNTOS];
    for (int p = 0; p < cuantos / 2; p++) {
      xs[p] = n[2 * p]; ys[p] = n[2 * p + 1];
    }
    ruta.fijarRuta(xs, ys, cuantos / 2);
  } else if (c == 's' || c == '0') {
    ruta.cancelar();
    portENTER_CRITICAL(&cerrojo);
    comp.vRef = comp.wRef = 0;
    if (c == '0') comp.ponerACero = true;
    portEXIT_CRITICAL(&cerrojo);
  }
}

void resto(void*) {
  String linea;
  TickType_t ultimo = xTaskGetTickCount();
  uint32_t n = 0;
  for (;;) {
    vTaskDelayUntil(&ultimo, pdMS_TO_TICKS(50));  // 20 Hz
    while (Serial.available()) {
      const char ch = Serial.read();
      if (ch == '\n') { orden(linea); linea = ""; }
      else linea += ch;
    }
    portENTER_CRITICAL(&cerrojo);
    const Compartido c = comp;
    portEXIT_CRITICAL(&cerrojo);
    if (ruta.activa()) {          // navegación: decide (v, w)
      float v, w;
      if (ruta.paso(robot, c.pose, v, w)) Serial.println("# llegado");
      portENTER_CRITICAL(&cerrojo);
      comp.vRef = v; comp.wRef = w;
      portEXIT_CRITICAL(&cerrojo);
    }
    if (++n % 2 == 0) {           // telemetría a 10 Hz
      Serial.printf("o %lu %.4f %.4f %.4f %.3f %.3f\n",
                    (unsigned long)millis(), c.pose.x, c.pose.y,
                    c.pose.th, c.v, c.w);
    }
    if (n % 100 == 0) {
      Serial.printf("# calculo maximo %lu us\n",
                    (unsigned long)c.usMax);
    }
  }
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  encI.iniciar(ENC_IA, ENC_IB, 1000);
  encD.iniciar(ENC_DA, ENC_DB, 1000);
  puenteI.iniciar(PIN_I1, PIN_I2, 20000);
  puenteD.iniciar(PIN_D1, PIN_D2, 20000);
  xTaskCreatePinnedToCore(resto, "resto", 6144, nullptr, 5, nullptr,
                          NUCLEO_RESTO);
  xTaskCreatePinnedToCore(control, "control", 4096, nullptr,
                          configMAX_PRIORITIES - 2, &tareaControl,
                          NUCLEO_CONTROL);
  Serial.printf("# control en el núcleo %d, resto en el %d\n",
                (int)NUCLEO_CONTROL, (int)NUCLEO_RESTO);
}

void loop() { vTaskDelete(nullptr); }  // todo va en las tareas
