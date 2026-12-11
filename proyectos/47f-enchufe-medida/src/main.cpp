// Capítulo 47 — Enchufe Zigbee de baja tensión (12 V) con medida de
// potencia. Endpoint 1: cluster On/Off (enciende la carga con un
// MOSFET). Endpoint 2: cluster Electrical Measurement con tensión,
// corriente y potencia medidas por un INA219. Va enchufado, así que
// hace de router de la malla.
#include <Arduino.h>
#ifndef ZIGBEE_MODE_ZCZR
#error "Compila con -DZIGBEE_MODE_ZCZR y la partición zigbee_zczr.csv"
#endif
#include <Wire.h>
#include <Adafruit_INA219.h>
#include "Zigbee.h"

constexpr uint8_t PIN_SDA = 10;  // I2C del INA219
constexpr uint8_t PIN_SCL = 11;
// puerta del MOSFET de canal N (a través de 100 Ω)
constexpr uint8_t PIN_MOSFET = 22;
constexpr uint8_t PIN_BOTON = 9;  // BOOT: conmuta la carga a mano
constexpr uint32_t MEDIDA_MS = 2000;

ZigbeePowerOutlet enchufe(1);
ZigbeeElectricalMeasurement medida(2);
Adafruit_INA219 ina;
bool hayIna = false;

void alCambiarEnchufe(bool encendido) {
  digitalWrite(PIN_MOSFET, encendido);
  Serial.printf("Carga %s\n", encendido ? "encendida" : "apagada");
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_MOSFET, OUTPUT);
  digitalWrite(PIN_MOSFET, LOW);
  pinMode(PIN_BOTON, INPUT_PULLUP);
  Wire.begin(PIN_SDA, PIN_SCL);
  // 32 V y 2 A de fondo de escala por defecto
  hayIna = ina.begin(&Wire);

  enchufe.setManufacturerAndModel("LibroESP32", "LibroEnchufe47f");
  enchufe.onPowerOutletChange(alCambiarEnchufe);
  // Unidades ZCL: valor × multiplicador / divisor. Tensión en mV,
  // corriente en mA, potencia en mW
  for (auto tipo : {ZIGBEE_DC_MEASUREMENT_TYPE_VOLTAGE,
                    ZIGBEE_DC_MEASUREMENT_TYPE_CURRENT,
                    ZIGBEE_DC_MEASUREMENT_TYPE_POWER}) {
    medida.addDCMeasurement(tipo);
    medida.setDCMultiplierDivisor(tipo, 1, 1000);
  }
  medida.setDCMinMaxValue(ZIGBEE_DC_MEASUREMENT_TYPE_VOLTAGE, 0, 26000);
  medida.setDCMinMaxValue(ZIGBEE_DC_MEASUREMENT_TYPE_CURRENT, -3200,
                          3200);
  medida.setDCMinMaxValue(ZIGBEE_DC_MEASUREMENT_TYPE_POWER, 0, 32000);
  Zigbee.addEndpoint(&enchufe);
  Zigbee.addEndpoint(&medida);
  if (!Zigbee.begin(ZIGBEE_ROUTER)) ESP.restart();
  Serial.print("Buscando red");
  while (!Zigbee.connected()) {
    Serial.print('.');
    delay(100);
  }
  // Informes automáticos: cada 5…60 s, o antes si cambia 100 mV, 10 mA
  // o 100 mW
  medida.setDCReporting(ZIGBEE_DC_MEASUREMENT_TYPE_VOLTAGE, 5, 60, 100);
  medida.setDCReporting(ZIGBEE_DC_MEASUREMENT_TYPE_CURRENT, 5, 60, 10);
  medida.setDCReporting(ZIGBEE_DC_MEASUREMENT_TYPE_POWER, 5, 60, 100);
  Serial.printf("\nRouter en la red; INA219 %s\n",
                hayIna ? "presente" : "AUSENTE");
}

void loop() {
  static uint32_t ultima = 0;
  if (hayIna && millis() - ultima > MEDIDA_MS) {
    ultima = millis();
    // tensión en la fuente
    float v = ina.getBusVoltage_V() + ina.getShuntVoltage_mV() / 1000;
    float i = ina.getCurrent_mA();
    float p = ina.getPower_mW();
    medida.setDCMeasurement(ZIGBEE_DC_MEASUREMENT_TYPE_VOLTAGE,
                            (int16_t)(v * 1000));
    medida.setDCMeasurement(ZIGBEE_DC_MEASUREMENT_TYPE_CURRENT,
                            (int16_t)i);
    medida.setDCMeasurement(ZIGBEE_DC_MEASUREMENT_TYPE_POWER,
                            (int16_t)p);
    Serial.printf("%.3f V  %.1f mA  %.0f mW\n", v, i, p);
  }
  if (digitalRead(PIN_BOTON) == LOW) {
    // cambia, avisa a la red y llama al callback
    enchufe.setState(!enchufe.getPowerOutletState());
    while (digitalRead(PIN_BOTON) == LOW) delay(10);
  }
  delay(10);
}
