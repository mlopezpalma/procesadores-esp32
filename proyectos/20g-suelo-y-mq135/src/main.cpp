// Capítulo 20, proyecto g — Dos sensores analógicos.
// Humedad de suelo capacitiva: calibración en dos puntos (aire y
// agua) guardada en NVS. MQ-135: resistencia Rs de la capa sensible
// a partir de la tensión de su salida, tras un divisor que la baja
// de 5 V a menos de 3,1 V, y la razón Rs/R0 frente al aire limpio.
// Órdenes: 'a' sonda al aire, 'w' sonda en agua, 'r' aire limpio R0.
#include <Arduino.h>
#include <Preferences.h>

// Entradas del ADC1 (el ADC2 no se puede usar con WiFi)
#if CONFIG_IDF_TARGET_ESP32
constexpr uint8_t PIN_SUELO = 34, PIN_MQ = 35;   // solo entrada
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr uint8_t PIN_SUELO = 1, PIN_MQ = 2;
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr uint8_t PIN_SUELO = 3, PIN_MQ = 4;   // GPIO2: de arranque
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr uint8_t PIN_SUELO = 2, PIN_MQ = 3;   // 4 y 5: de arranque
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr uint8_t PIN_SUELO = 1, PIN_MQ = 2;
#endif
// MQ-135: circuito de la hoja de datos con Vc = 5 V y la resistencia
// de carga RL del módulo (mídela sin alimentación: varía según el
// fabricante). Divisor de 22 kΩ (arriba) y 33 kΩ (abajo) al ADC.
constexpr float VC = 5.0f;             // V, alimentación del MQ-135
constexpr float RL = 20000.0f;         // Ω, cambia por la tuya
constexpr float R_ARRIBA = 22000.0f, R_ABAJO = 33000.0f;
constexpr float K_DIV = R_ABAJO / (R_ARRIBA + R_ABAJO);
// El divisor queda en paralelo con RL y la carga: se tiene en cuenta
constexpr float RL_EF = RL * (R_ARRIBA + R_ABAJO) /
                        (RL + R_ARRIBA + R_ABAJO);

Preferences nvs;
float mvAire = 2800, mvAgua = 1400;    // valores provisionales
float r0 = NAN;                        // Rs en aire limpio

float leerMv(uint8_t pin) {            // media de 64 lecturas
  uint32_t s = 0;
  for (int i = 0; i < 64; i++) s += analogReadMilliVolts(pin);
  return s / 64.0f;
}

float humedadSuelo(float mv) {         // recta por los dos puntos
  float h = 100.0f * (mvAire - mv) / (mvAire - mvAgua);
  return constrain(h, 0.0f, 100.0f);
}

float resistenciaMq(float mvAdc) {     // Rs = RL·(Vc − Vout)/Vout
  float vout = mvAdc / 1000.0f / K_DIV;
  if (vout < 0.01f) return NAN;
  return RL_EF * (VC - vout) / vout;
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  analogSetAttenuation(ADC_11db);      // rango de unos 0-3,1 V
  nvs.begin("cap20g", false);
  mvAire = nvs.getFloat("aire", mvAire);
  mvAgua = nvs.getFloat("agua", mvAgua);
  r0 = nvs.getFloat("r0", NAN);
  Serial.printf("aire %.0f mV, agua %.0f mV, R0 %.0f Ω\n", mvAire,
                mvAgua, r0);
  Serial.println("ms,suelo_mV,suelo_pct,mq_mV,Rs_kohm,Rs_R0");
}

void loop() {
  static uint32_t tAnterior = 0;
  if (Serial.available()) {
    char c = Serial.read();
    if (c == 'a') nvs.putFloat("aire", mvAire = leerMv(PIN_SUELO));
    if (c == 'w') nvs.putFloat("agua", mvAgua = leerMv(PIN_SUELO));
    if (c == 'r') {
      r0 = resistenciaMq(leerMv(PIN_MQ));
      nvs.putFloat("r0", r0);
    }
    Serial.printf("# aire %.0f mV, agua %.0f mV, R0 %.0f Ω\n", mvAire,
                  mvAgua, r0);
  }
  if (millis() - tAnterior < 2000) return;
  tAnterior = millis();
  float mvS = leerMv(PIN_SUELO), mvM = leerMv(PIN_MQ);
  float rs = resistenciaMq(mvM);
  Serial.printf("%lu,%.0f,%.1f,%.0f,%.1f,%.3f\n",
                (unsigned long)tAnterior, mvS, humedadSuelo(mvS), mvM,
                rs / 1000.0f, rs / r0);
}
