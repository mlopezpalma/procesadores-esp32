// Capítulo 27b — TMC2209 por UART con TMCStepper y FastAccelStepper.
// La UART del TMC2209 es de un solo hilo (PDN_UART): TX llega por una
// resistencia de 1 kΩ y RX va directo, así que el ESP32 oye su propio
// eco; TMCStepper lo descarta buscando la cabecera de la respuesta.
// Los pasos los genera el hardware (FastAccelStepper); la corriente,
// los micropasos y el modo (StealthChop o SpreadCycle) se fijan por
// software. El homing usa StallGuard: al chocar contra el tope, la
// carga sube, SG_RESULT baja y el pin DIAG da un pulso.
// Órdenes: h (homing), g 1600 (ir a), c 600 (mA eficaces),
//          s 0|1 (StealthChop|SpreadCycle), u 60 (umbral SGTHRS)
#include <Arduino.h>
#include <FastAccelStepper.h>
#include <TMCStepper.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_STEP = 25, PIN_DIR = 26, PIN_EN = 27;
constexpr int PIN_RX = 18, PIN_TX = 19, PIN_DIAG = 34;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_STEP = 4, PIN_DIR = 5, PIN_EN = 6;
constexpr int PIN_RX = 17, PIN_TX = 18, PIN_DIAG = 7;
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_STEP = 4, PIN_DIR = 5, PIN_EN = 10;
constexpr int PIN_RX = 6, PIN_TX = 7, PIN_DIAG = 3;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_STEP = 18, PIN_DIR = 19, PIN_EN = 20;
constexpr int PIN_RX = 10, PIN_TX = 11, PIN_DIAG = 21;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_STEP = 10, PIN_DIR = 11, PIN_EN = 12;
constexpr int PIN_RX = 4, PIN_TX = 5, PIN_DIAG = 13;
#endif

constexpr float R_SENSE = 0.11f;     // ohmios; mira tu módulo
constexpr uint8_t DIRECCION = 0b00;  // MS1 y MS2 a GND
constexpr uint16_t MICROPASOS = 16;
constexpr uint32_t V_HOMING = 1600;  // micropasos/s (media vuelta/s)
constexpr uint32_t V_NORMAL = 6400, ACELERACION = 20000;

TMC2209Stepper driver(&Serial1, R_SENSE, DIRECCION);
FastAccelStepperEngine motor;
FastAccelStepper *eje = nullptr;
volatile bool choque = false;

void IRAM_ATTR alChocar() { choque = true; }   // pulso en DIAG

void configurarDriver(uint16_t mA) {
  driver.begin();
  driver.pdn_disable(true);         // PDN_UART es UART, no apagado
  driver.mstep_reg_select(true);    // micropasos por registro
  driver.I_scale_analog(false);     // corriente por software
  driver.toff(4);                   // activa los puentes
  driver.blank_time(24);
  driver.rms_current(mA);           // IRUN; IHOLD = la mitad
  driver.microsteps(MICROPASOS);
  driver.en_spreadCycle(false);     // StealthChop (silencioso)
  driver.pwm_autoscale(true);       // StealthChop ajusta su PWM
  driver.TCOOLTHRS(0xFFFFF);        // StallGuard a toda velocidad
  driver.SGTHRS(60);                // choque si SG_RESULT <= 120
}

// Busca el tope girando hacia atrás hasta que StallGuard avisa.
// Se ignoran los primeros 100 ms: al arrancar, la medida no vale.
bool homing() {
  eje->setSpeedInHz(V_HOMING);
  eje->runBackward();
  const uint32_t t0 = millis();
  choque = false;
  while (millis() - t0 < 8000) {
    if (millis() - t0 < 100) choque = false;
    if (choque) {
      eje->forceStopAndNewPosition(0);
      Serial.printf("tope en %lu ms, SG=%u\n",
                    (unsigned long)(millis() - t0),
                    driver.SG_RESULT());
      eje->setSpeedInHz(V_NORMAL);
      return true;
    }
    delay(1);
  }
  eje->forceStop();
  return false;                       // no encontró el tope
}

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(20);
  delay(1500);
  Serial1.begin(115200, SERIAL_8N1, PIN_RX, PIN_TX);
  configurarDriver(600);
  Serial.printf("conexión UART: %s\n",
                driver.test_connection() == 0 ? "bien" : "MAL");
  pinMode(PIN_DIAG, INPUT);
  attachInterrupt(PIN_DIAG, alChocar, RISING);
  motor.init();
  eje = motor.stepperConnectToPin(PIN_STEP);
  if (!eje) { Serial.println("sin generador de pasos"); return; }
  eje->setDirectionPin(PIN_DIR);
  eje->setEnablePin(PIN_EN);          // activo a nivel bajo
  eje->setAutoEnable(true);
  eje->setSpeedInHz(V_NORMAL);
  eje->setAcceleration(ACELERACION);
}

void loop() {
  static uint32_t t = 0;
  if (eje && eje->isRunning() && millis() - t > 100) {
    t = millis();                     // carga medida, 0…510
    Serial.printf("pos=%ld SG=%u\n", (long)eje->getCurrentPosition(),
                  driver.SG_RESULT());
  }
  if (!eje || !Serial.available()) return;
  String l = Serial.readStringUntil('\n');
  l.trim();
  const long x = l.length() > 2 ? l.substring(2).toInt() : 0;
  switch (l.length() ? l[0] : ' ') {
    case 'h': Serial.println(homing() ? "en casa" : "sin tope"); break;
    case 'g': eje->moveTo(x); break;
    case 'c': driver.rms_current(x);
              Serial.printf("IRUN=%u -> %u mA\n", driver.irun(),
                            driver.rms_current()); break;
    case 's': driver.en_spreadCycle(x != 0); break;
    case 'u': driver.SGTHRS(x); break;
    default: Serial.println("h, g N, c mA, s 0|1, u N");
  }
}
