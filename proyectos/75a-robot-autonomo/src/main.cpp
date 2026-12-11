// Capítulo 75, proyecto 75a — Robot autónomo de dos núcleos.
// Sigue una cinta negra con la cámara, frena ante obstáculos (láser),
// se para si el radar ve a una persona en su pasillo, vigila vuelco y
// batería, obedece al móvil por Web Bluetooth y publica su telemetría
// por MQTT. Reparto (ESP32-S3, XIAO ESP32S3 Sense):
//   núcleo 1: control 200 Hz (prioridad 23) y visión 25 Hz (5)
//   núcleo 0: comportamiento 50 Hz (10), sensores 30 Hz (8),
//             telemetría y BLE 10 Hz (3), y las pilas WiFi y BLE
#include <Wire.h>
#include "compartido.h"
#include "mpu6050_crudo.h"
#include "pines.h"

Compartido comp;
portMUX_TYPE cerrojo = portMUX_INITIALIZER_UNLOCKED;
SemaphoreHandle_t busI2C = nullptr;
void iniciarSensores();

void setup() {
  Serial.begin(115200);
  delay(1500);
  busI2C = xSemaphoreCreateMutex();
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  if (!mpu::iniciar(3, 4)) Serial.println("# MPU-6050 no contesta");
  iniciarSensores();
  iniciarMando();
  // Núcleo 1: tiempo real, sin radio
  xTaskCreatePinnedToCore(tareaControl, "control", 4096, nullptr, 23,
                          &manejadorControl, 1);
  xTaskCreatePinnedToCore(tareaVision, "vision", 6144, nullptr, 5,
                          nullptr, 1);
  // Núcleo 0: con la WiFi y el Bluetooth
  xTaskCreatePinnedToCore(tareaComportamiento, "comport", 4096, nullptr,
                          10, nullptr, 0);
  xTaskCreatePinnedToCore(tareaSensores, "sensores", 4096, nullptr, 8,
                          nullptr, 0);
  xTaskCreatePinnedToCore(tareaTelemetria, "telem", 6144, nullptr, 3,
                          nullptr, 0);
  Serial.println("# 75a en marcha: control y visión en el núcleo 1");
}

void loop() {                    // cada 5 s, los peores tiempos
  delay(5000);
  Compartido c;
  conCerrojo([&] { c = comp; });
  Serial.printf("# estado %u motivo %u  us: control %lu  vision %lu  "
                "comport %lu  sensores %lu\n", c.estado, c.motivo,
                (unsigned long)c.usControl, (unsigned long)c.usVision,
                (unsigned long)c.usComp, (unsigned long)c.usSensores);
}
