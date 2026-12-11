// Capítulo 54b — El ESP32 como esclavo Modbus RTU con eModbus.
// Dirección 10, 19 200 baudios 8E1 (lo que la norma pide por
// defecto). El mapa de registros está en include/mapa.h: dos relés
// (bobinas), un pulsador (entrada), tiempo encendido, ADC, peticiones
// y temperatura (lectura), y periodo y umbral (retención).
// La UART1 en modo RS-485 semidúplex gobierna DE/RE (proyecto 10c).
#include <Arduino.h>
#include <ModbusServerRTU.h>
#include "mapa.h"

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_RX = 26, PIN_TX = 27, PIN_DE = 25;
constexpr int PIN_RELE[2] = {32, 33};
constexpr int PIN_PULSADOR = 4, PIN_ADC = 34;
#elif CONFIG_IDF_TARGET_ESP32S2
constexpr int PIN_RX = 18, PIN_TX = 17, PIN_DE = 16;
constexpr int PIN_RELE[2] = {33, 34};
constexpr int PIN_PULSADOR = 35, PIN_ADC = 1;
#elif CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_RX = 4, PIN_TX = 5, PIN_DE = 6;
constexpr int PIN_RELE[2] = {15, 16};
constexpr int PIN_PULSADOR = 17, PIN_ADC = 1;
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_RX = 4, PIN_TX = 5, PIN_DE = 6;
constexpr int PIN_RELE[2] = {10, 1};
constexpr int PIN_PULSADOR = 0, PIN_ADC = 3;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_RX = 6, PIN_TX = 7, PIN_DE = 3;
constexpr int PIN_RELE[2] = {18, 19};
constexpr int PIN_PULSADOR = 20, PIN_ADC = 1;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_RX = 10, PIN_TX = 11, PIN_DE = 12;
constexpr int PIN_RELE[2] = {4, 5};
constexpr int PIN_PULSADOR = 0, PIN_ADC = 1;
#endif

constexpr uint8_t DIRECCION = 10;
constexpr uint32_t BAUDIOS = 19200;
ModbusServerRTU servidor(2000);          // plazo interno de 2 s

void setup() {
  Serial.begin(115200);
  for (int p : PIN_RELE) pinMode(p, OUTPUT);
  pinMode(PIN_PULSADOR, INPUT_PULLUP);
  RTUutils::prepareHardwareSerial(Serial1);  // búferes a medida
  Serial1.begin(BAUDIOS, SERIAL_8E1, PIN_RX, PIN_TX);
  Serial1.setPins(-1, -1, -1, PIN_DE);   // RTS = DE y /RE
  Serial1.setMode(UART_MODE_RS485_HALF_DUPLEX);
  mapa::registrar(servidor, DIRECCION);
  servidor.begin(Serial1);               // su propia tarea FreeRTOS
  Serial.printf("Esclavo Modbus %u a %lu baudios 8E1\n", DIRECCION,
                (unsigned long)BAUDIOS);
}

void loop() {
  static uint32_t ultimo = 0;
  // Las salidas siguen a las bobinas siempre, no solo al escribirlas
  for (int i = 0; i < 2; i++)
    digitalWrite(PIN_RELE[i], mapa::bobinas[i]);
  mapa::entradas[0] = digitalRead(PIN_PULSADOR) == LOW;
  if (millis() - ultimo < mapa::retencion[0]) return;
  ultimo = millis();
  const uint32_t s = millis() / 1000;
  const uint32_t mv = analogReadMilliVolts(PIN_ADC);
  mapa::lectura[0] = s >> 16;            // palabra alta primero
  mapa::lectura[1] = s & 0xFFFF;
  mapa::lectura[2] = mv;
  mapa::lectura[3] = servidor.getMessageCount() & 0xFFFF;
  mapa::lectura[4] = int16_t(lroundf(temperatureRead() * 10));
  if (mv > mapa::retencion[1])
    Serial.printf("Alarma: %lu mV > %u mV\n", (unsigned long)mv,
                  mapa::retencion[1]);
}
