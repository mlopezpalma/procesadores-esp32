// Capítulo 47, ejercicio 12 — El sensor dormido 47a informa también su
// batería. Mide la LiPo con un divisor 1:2 de 1 MΩ en GPIO1 y la
// publica en el cluster Power Configuration (0x0001): tensión en
// décimas de voltio y porcentaje.
#include <Arduino.h>
#ifndef ZIGBEE_MODE_ED
#error "Compila con -DZIGBEE_MODE_ED y la partición zigbee.csv"
#endif
#include <Wire.h>
#include <Adafruit_AHTX0.h>
#include "Zigbee.h"

// I2C del AHT20 (mismo GPIO en C6 y H2)
constexpr uint8_t PIN_SDA = 10;
constexpr uint8_t PIN_SCL = 11;
// punto medio del divisor 1:2 (ADC1 en C6 y H2)
constexpr uint8_t PIN_BATERIA = 1;
constexpr float V_VACIA = 3.3f,
                // LiPo: 0 % y 100 % (aproximación lineal)
    V_LLENA = 4.2f;
// BOOT: pulsado al despertar → reinicio de fábrica de Zigbee
constexpr uint8_t PIN_BOTON = 9;
constexpr uint8_t ENDPOINT = 10;
constexpr uint32_t PERIODO_S = 300;  // tiempo dormido entre medidas
// máximo para reengancharse a la red
constexpr uint32_t ESPERA_RED_MS = 10000;
// máximo para la confirmación de un informe
constexpr uint32_t ESPERA_ACK_MS = 1000;
constexpr uint8_t INTENTOS = 3;

ZigbeeTempSensor sensor(ENDPOINT);
Adafruit_AHTX0 aht;
// informes sin confirmar (temperatura y humedad)
volatile uint8_t pendientes = 0;
volatile bool fallo = false;
RTC_DATA_ATTR uint32_t despertares = 0;  // se conserva en deep sleep

// Respuesta por defecto del coordinador a cada informe (Report
// Attributes)
void alResponder(zb_cmd_type_t orden, esp_zb_zcl_status_t estado,
                 uint8_t ep, uint16_t cluster) {
  if (orden != ZB_CMD_REPORT_ATTRIBUTE || ep != ENDPOINT) return;
  if (estado == ESP_ZB_ZCL_STATUS_SUCCESS) {
    if (pendientes) pendientes--;
  } else {
    fallo = true;
  }
}

[[noreturn]] void dormir() {
  Serial.printf("Despierto %lu ms (despertar %lu); a dormir %lu s\n",
                millis(), despertares, PERIODO_S);
  Serial.flush();
  esp_sleep_enable_timer_wakeup((uint64_t)PERIODO_S * 1000000ULL);
  esp_deep_sleep_start();
}

void setup() {
  Serial.begin(115200);
  despertares++;
  pinMode(PIN_BOTON, INPUT_PULLUP);
  Wire.begin(PIN_SDA, PIN_SCL);
  bool hayAht = aht.begin(&Wire);

  // Descripción del endpoint: clusters 0x0402 (temperatura) y 0x0405
  // (humedad)
  sensor.setManufacturerAndModel("LibroESP32", "LibroSensor47a");
  sensor.setMinMaxValue(-40, 85);  // rango del AHT20 (hoja de datos)
  sensor.setTolerance(0.3);
  sensor.addHumiditySensor(0, 100, 2);
  // batería al 100 % y 3,7 V
  sensor.setPowerSource(ZB_POWER_SOURCE_BATTERY, 100, 37);
  Zigbee.onGlobalDefaultResponse(alResponder);
  Zigbee.addEndpoint(&sensor);

  // Dispositivo final que no escucha mientras duerme; consulta al padre
  // cada 10 s si está despierto
  esp_zb_cfg_t cfg = ZIGBEE_DEFAULT_ED_CONFIG();
  cfg.nwk_cfg.zed_cfg.keep_alive = 10000;
  Zigbee.setTimeout(ESPERA_RED_MS);
  // sin red: se reintenta en el próximo despertar
  if (!Zigbee.begin(&cfg, false)) dormir();
  if (digitalRead(PIN_BOTON) == LOW) {
    Serial.println("BOOT pulsado: reinicio de fábrica de Zigbee");
    Zigbee.factoryReset();  // borra la red guardada y reinicia
  }
  uint32_t t0 = millis();
  while (!Zigbee.connected()) {
    if (millis() - t0 > ESPERA_RED_MS) dormir();
    delay(20);
  }

  // Medida: el AHT20 tarda unos 80 ms en convertir
  float temp, hum = 0;
  if (hayAht) {
    sensors_event_t h, t;
    aht.getEvent(&h, &t);
    temp = t.temperature;
    hum = h.relative_humidity;
  } else {
    temp = temperatureRead();  // sin AHT20: sensor interno del chip
  }
  sensor.setTemperature(temp);
  sensor.setHumidity(hum);
  // Batería: media de 8 lecturas; el divisor divide por 2
  uint32_t mv = 0;
  for (int i = 0; i < 8; i++) mv += analogReadMilliVolts(PIN_BATERIA);
  float vbat = 2.0f * mv / 8 / 1000;
  float frac =
      constrain((vbat - V_VACIA) / (V_LLENA - V_VACIA), 0.0f, 1.0f);
  // unidades de 100 mV
  sensor.setBatteryVoltage((uint8_t)lroundf(vbat * 10));
  sensor.setBatteryPercentage((uint8_t)lroundf(frac * 100));
  sensor.reportBatteryPercentage();

  // Informe y espera de las dos confirmaciones, con reintentos
  for (uint8_t i = 0; i < INTENTOS; i++) {
    pendientes = 2;
    fallo = false;
    sensor.report();
    uint32_t t1 = millis();
    while (pendientes && !fallo && millis() - t1 < ESPERA_ACK_MS)
      delay(10);
    if (!pendientes) break;
  }
  Serial.printf("T = %.2f °C, HR = %.1f %%, batería %.2f V, %s\n", temp,
                hum, vbat, pendientes ? "sin confirmar" : "confirmado");
  dormir();
}

void loop() {}
