// Capítulo 28c — FOC con SimpleFOC y el encoder magnético AS5600.
// Motor de cardán (gimbal) con un puente de tres medios puentes
// (SimpleFOC Mini, DRV8313…). SimpleFOC usa el MCPWM donde existe
// (ESP32, S3, C6) y el LEDC donde no (S2, C3).
// Reparto en los chips de dos núcleos:
//   núcleo 1: tarea «foc», sin pausas: loopFOC() y move()
//   núcleo 0: tarea «ordenes»: monitor serie e informe
// Las dos solo comparten variables atómicas: la tarea de órdenes
// pide y la del lazo aplica, siempre al principio de una vuelta.
// Órdenes: m 0|1|2 (par en V | velocidad en rad/s | ángulo en rad)
//          t 2.5 (objetivo en las unidades del modo)
#include <Arduino.h>
#include <SimpleFOC.h>
#include <atomic>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_A = 25, PIN_B = 26, PIN_C = 27, PIN_EN = 14;
constexpr int PIN_SDA = 21, PIN_SCL = 22;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_A = 4, PIN_B = 5, PIN_C = 6, PIN_EN = 7;
constexpr int PIN_SDA = 8, PIN_SCL = 9;
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_A = 3, PIN_B = 4, PIN_C = 5, PIN_EN = 10;
constexpr int PIN_SDA = 6, PIN_SCL = 7;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_A = 18, PIN_B = 19, PIN_C = 20, PIN_EN = 21;
constexpr int PIN_SDA = 6, PIN_SCL = 7;
#endif

constexpr int PARES_POLOS = 7;          // 14 imanes (cuéntalos)
constexpr float V_FUENTE = 12.0f;       // tensión del puente
constexpr float V_LIMITE = 3.0f;        // ≈ 0,3 A en 10 Ω de fase
constexpr uint32_t F_I2C = 400000;      // AS5600: hasta 1 MHz

BLDCMotor motor(PARES_POLOS);
BLDCDriver3PWM driver(PIN_A, PIN_B, PIN_C, PIN_EN);
MagneticSensorI2C sensor(AS5600_I2C);

std::atomic<float> objetivo{0};         // lo escribe «ordenes»
std::atomic<int> modoPedido{0};
std::atomic<uint32_t> vueltasLazo{0};   // lo escribe «foc»

void aplicarModo(int m) {
  motor.controller = m == 2   ? MotionControlType::angle
                     : m == 1 ? MotionControlType::velocity
                              : MotionControlType::torque;
}

void tareaFOC(void *) {
  int modo = 0;
  for (;;) {
    const int m = modoPedido.load();
    if (m != modo) { aplicarModo(m); modo = m; }
    motor.loopFOC();                    // sensor -> Park -> SVPWM
    motor.move(objetivo.load());        // lazos de velocidad/ángulo
    vueltasLazo++;
#if portNUM_PROCESSORS == 1
    // un solo núcleo: cede la CPU para que la IDLE y el USB corran
    if ((vueltasLazo & 255) == 0) vTaskDelay(1);
#endif
  }
}

void tareaOrdenes(void *) {
  uint32_t antes = 0, t = millis();
  for (;;) {
    if (Serial.available()) {
      String l = Serial.readStringUntil('\n');
      l.trim();
      const float x = l.length() > 2 ? l.substring(2).toFloat() : 0;
      if (l.startsWith("m")) { modoPedido = int(x); objetivo = 0; }
      else if (l.startsWith("t")) objetivo = x;
    }
    if (millis() - t >= 1000) {
      t += 1000;
      const uint32_t n = vueltasLazo.load();
      Serial.printf("lazo %lu Hz | núcleo %d | ángulo %.3f rad | "
                    "vel %.2f rad/s | Uq %.2f V\n",
                    (unsigned long)(n - antes), xPortGetCoreID(),
                    motor.shaft_angle, motor.shaft_velocity,
                    motor.voltage.q);
      antes = n;
    }
    vTaskDelay(pdMS_TO_TICKS(5));
  }
}

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(20);
  delay(1500);
  Wire.begin(PIN_SDA, PIN_SCL, F_I2C);
  sensor.init(&Wire);                   // AS5600 en 0x36, 12 bits
  motor.linkSensor(&sensor);
  driver.voltage_power_supply = V_FUENTE;
  driver.voltage_limit = V_LIMITE;
  driver.init();
  motor.linkDriver(&driver);
  motor.foc_modulation = FOCModulationType::SpaceVectorPWM;
  motor.torque_controller = TorqueControlType::voltage;
  motor.voltage_limit = V_LIMITE;
  motor.velocity_limit = 20;            // rad/s en modo ángulo
  motor.PID_velocity.P = 0.2f;          // V por rad/s
  motor.PID_velocity.I = 2.0f;
  motor.LPF_velocity.Tf = 0.01f;        // filtro de la velocidad
  motor.P_angle.P = 10.0f;              // rad/s por rad
  aplicarModo(0);
  motor.useMonitoring(Serial);
  motor.init();
  motor.initFOC();                      // alinea el cero eléctrico
#if portNUM_PROCESSORS > 1
  xTaskCreatePinnedToCore(tareaFOC, "foc", 4096, nullptr, 5,
                          nullptr, 1);
  xTaskCreatePinnedToCore(tareaOrdenes, "ordenes", 4096, nullptr,
                          1, nullptr, 0);
#else
  xTaskCreate(tareaFOC, "foc", 4096, nullptr, 2, nullptr);
  xTaskCreate(tareaOrdenes, "ordenes", 4096, nullptr, 1, nullptr);
#endif
}

void loop() { vTaskDelete(nullptr); }   // loop() no hace falta
