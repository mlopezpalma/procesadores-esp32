// Capítulo 29, proyecto 29b — Seguidor de línea con PID.
// Una regleta de sensores de reflexión IR (TCRT5000 o QTR analógico)
// mira el suelo 6 cm por delante de las ruedas. Cada 2 ms se leen
// con el ADC, se normalizan con la calibración (blanco 0, negro 1) y
// la posición de la línea es el centroide de las lecturas. Un PID
// convierte esa posición en giro w; v es constante y la cinemática
// inversa reparte (v, w) entre las dos ruedas.
// Órdenes: kp 333   kd 0   ki 0   v 0.3   (v en m/s)   g (arranca)
#include <Arduino.h>
#include "motores_ledc.h"

// Sensores en canales del ADC1 (el ADC2 no convive con la WiFi)
#if CONFIG_IDF_TARGET_ESP32
constexpr int SENSORES[] = {36, 39, 34, 35, 32};
constexpr int M_I1 = 18, M_I2 = 19, M_D1 = 25, M_D2 = 26;
#elif CONFIG_IDF_TARGET_ESP32S2
constexpr int SENSORES[] = {1, 2, 3, 4, 5};
constexpr int M_I1 = 10, M_I2 = 11, M_D1 = 12, M_D2 = 13;
#elif CONFIG_IDF_TARGET_ESP32S3  // el 3 es de arranque en el S3
constexpr int SENSORES[] = {1, 2, 4, 5, 6};
constexpr int M_I1 = 15, M_I2 = 16, M_D1 = 17, M_D2 = 18;
#elif CONFIG_IDF_TARGET_ESP32C3  // ADC1: 0-4, y el 2 es de arranque
constexpr int SENSORES[] = {0, 1, 3, 4};
constexpr int M_I1 = 5, M_I2 = 6, M_D1 = 7, M_D2 = 10;
#elif CONFIG_IDF_TARGET_ESP32C6  // el 4 y el 5 son de arranque
constexpr int SENSORES[] = {0, 1, 2, 3, 6};
constexpr int M_I1 = 18, M_I2 = 19, M_D1 = 20, M_D2 = 21;
#else  // ESP32-H2: ADC1 en 1-5
constexpr int SENSORES[] = {1, 2, 3, 4, 5};
constexpr int M_I1 = 10, M_I2 = 11, M_D1 = 12, M_D2 = 13;
#endif
constexpr int N = sizeof(SENSORES) / sizeof(SENSORES[0]);
constexpr float SEPARACION = 0.015f;   // m entre sensores
constexpr float RADIO = 0.0325f, VIA = 0.150f;
constexpr float W_RUEDA_MAX = 19.9f;   // rad/s a tope (motor de 26b)
constexpr float DT = 0.002f;           // 500 Hz
constexpr float UMBRAL = 0.3f;         // suma mínima: «veo la línea»

MotorLedc motorI, motorD;
int blanco[N], negro[N];               // calibración (cuentas)
float kp = 333, ki = 0, kd = 0, vCrucero = 0.3f;
bool enMarcha = false;

// Calibración: durante 4 s pasa la regleta a mano sobre la línea
void calibrar() {
  for (int k = 0; k < N; k++) { blanco[k] = 4095; negro[k] = 0; }
  const uint32_t t0 = millis();
  while (millis() - t0 < 4000) {
    for (int k = 0; k < N; k++) {
      const int c = analogRead(SENSORES[k]);
      blanco[k] = min(blanco[k], c);
      negro[k] = max(negro[k], c);
    }
    delay(2);
  }
}

// Posición de la línea (m, + a la izquierda); false si no se ve
bool posicionLinea(float& e) {
  float suma = 0, momento = 0;
  for (int k = 0; k < N; k++) {
    const int rango = max(1, negro[k] - blanco[k]);
    float s = float(analogRead(SENSORES[k]) - blanco[k]) / rango;
    s = constrain(s, 0.0f, 1.0f);
    // sensor 0 a la derecha, N-1 a la izquierda
    const float pos = (k - (N - 1) / 2.0f) * SEPARACION;
    suma += s;
    momento += s * pos;
  }
  if (suma < UMBRAL) return false;
  e = momento / suma;
  return true;
}

// (v, w) → ciclo de cada motor, suponiendo que la velocidad de la
// rueda es proporcional al ciclo (lazo abierto, sin encoders)
void mover(float v, float w) {
  const float wi = (v - w * VIA / 2) / RADIO;
  const float wd = (v + w * VIA / 2) / RADIO;
  const float mayor = max(fabsf(wi), fabsf(wd));
  const float f = mayor > W_RUEDA_MAX ? W_RUEDA_MAX / mayor : 1;
  motorI.fijar(wi * f / W_RUEDA_MAX);
  motorD.fijar(wd * f / W_RUEDA_MAX);
}

void orden(String linea) {
  linea.trim();
  const int esp = linea.indexOf(' ');
  const String clave = esp < 0 ? linea : linea.substring(0, esp);
  const float x = esp < 0 ? 0 : linea.substring(esp + 1).toFloat();
  if (clave == "kp") kp = x;
  else if (clave == "ki") ki = x;
  else if (clave == "kd") kd = x;
  else if (clave == "v") vCrucero = x;
  else if (clave == "g") enMarcha = !enMarcha;
}

void setup() {
  Serial.begin(115200);
  analogReadResolution(12);
  motorI.iniciar(M_I1, M_I2);
  motorD.iniciar(M_D1, M_D2);
  Serial.println("# calibrando: pasa la regleta sobre la línea");
  calibrar();
  for (int k = 0; k < N; k++)
    Serial.printf("# sensor %d: blanco %d negro %d\n", k, blanco[k],
                  negro[k]);
  Serial.println("# escribe g para arrancar");
}

void loop() {
  static uint32_t siguiente = micros();
  static float integral = 0, ePrevia = 0, ultimaE = 0;
  static String linea;
  static int n = 0;
  while (Serial.available()) {
    const char ch = Serial.read();
    if (ch == '\n') { orden(linea); linea = ""; } else linea += ch;
  }
  if (int32_t(micros() - siguiente) < 0) return;  // ritmo de 2 ms
  siguiente += uint32_t(DT * 1e6f);
  float e, w;
  if (posicionLinea(e)) {
    const float d = (e - ePrevia) / DT;
    ePrevia = e;
    ultimaE = e;
    w = kp * e + ki * integral + kd * d;
    if (fabsf(w) < 6) integral += e * DT;  // anti-windup
    w = constrain(w, -6.0f, 6.0f);
  } else {
    e = ultimaE;
    w = ultimaE >= 0 ? 6 : -6;  // perdida: gira hacia donde se fue
  }
  if (enMarcha) mover(vCrucero, w); else mover(0, 0);
  if (++n % 25 == 0)  // 20 Hz: posición en mm y giro
    Serial.printf("%.1f,%.2f\n", e * 1e3f, w);
}
