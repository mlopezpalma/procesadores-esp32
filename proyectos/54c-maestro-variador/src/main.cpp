// Capítulo 54c — Maestro Modbus RTU asíncrono con eModbus: un sensor
// RS-485 de temperatura y humedad (esclavo 2) y un variador de
// frecuencia (esclavo 3) que mueve un ventilador según la temperatura.
// Las peticiones van a una cola; la tarea de eModbus las envía de una
// en una y llama a alDato() o alError() con su ficha (token).
// SEGURIDAD: un variador mueve un motor. Prueba primero sin motor o
// con el motor desacoplado, con el paro de emergencia cableado en el
// propio variador (nunca por Modbus) y con su vigilancia de
// comunicación activada (ver el capítulo).
#include <Arduino.h>
#include <ModbusClientRTU.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_RX = 26, PIN_TX = 27, PIN_DE = 25, PIN_PERMISO = 4;
#elif CONFIG_IDF_TARGET_ESP32S2
constexpr int PIN_RX = 18, PIN_TX = 17, PIN_DE = 16, PIN_PERMISO = 35;
#elif CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_RX = 4, PIN_TX = 5, PIN_DE = 6, PIN_PERMISO = 17;
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_RX = 4, PIN_TX = 5, PIN_DE = 6, PIN_PERMISO = 0;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_RX = 6, PIN_TX = 7, PIN_DE = 3, PIN_PERMISO = 20;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_RX = 10, PIN_TX = 11, PIN_DE = 12, PIN_PERMISO = 0;
#endif

// Sensor: mapa habitual de los sensores RS-485 de tipo SHT20 (función
// 04, décimas). Compruébalo en el manual del tuyo.
constexpr uint8_t SENSOR = 2;
constexpr uint16_t REG_TEMP = 0x0001;    // y REG_TEMP + 1 = humedad
// Variador: EJEMPLO. Cada fabricante usa sus registros y sus valores;
// cámbialos por los del manual de tu variador antes de conectar nada.
constexpr uint8_t VARIADOR = 3;
constexpr uint16_t REG_ORDEN = 0x2000, REG_CONSIGNA = 0x2001;
constexpr uint16_t ORDEN_MARCHA = 1, ORDEN_PARO = 5;
constexpr float HZ_MIN = 20, HZ_MAX = 50;  // límites de la consigna
constexpr float T_ARRANQUE = 26, T_MAXIMA = 34;  // °C

enum Ficha : uint32_t { LEER_SENSOR = 1, ORDEN = 2, CONSIGNA = 3 };
ModbusClientRTU bus;                     // DE lo lleva la UART
volatile float temperatura = NAN, humedad = NAN;
volatile uint8_t fallosSeguidos = 0;

void alDato(ModbusMessage r, uint32_t ficha) {
  if (ficha == LEER_SENSOR) {
    uint16_t t, h;
    r.get(3, t);                         // tras id, función y contador
    r.get(5, h);
    temperatura = int16_t(t) / 10.0f;
    humedad = h / 10.0f;
    fallosSeguidos = 0;
  }
}

void alError(Modbus::Error e, uint32_t ficha) {
  ModbusError me(e);
  Serial.printf("Error en la ficha %lu: %02X %s\n",
                (unsigned long)ficha, (int)me, (const char*)me);
  if (ficha == LEER_SENSOR && fallosSeguidos < 255) fallosSeguidos++;
}

void escribir(uint32_t ficha, uint16_t reg, uint16_t valor) {
  const Error e = bus.addRequest(ficha, VARIADOR, WRITE_HOLD_REGISTER,
                                 reg, valor);
  if (e != SUCCESS)
    Serial.printf("Cola llena o petición mala: %02X\n", e);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_PERMISO, INPUT_PULLUP);    // a GND = permiso de marcha
  RTUutils::prepareHardwareSerial(Serial1);
  Serial1.begin(19200, SERIAL_8E1, PIN_RX, PIN_TX);
  Serial1.setPins(-1, -1, -1, PIN_DE);
  Serial1.setMode(UART_MODE_RS485_HALF_DUPLEX);
  bus.onDataHandler(alDato);
  bus.onErrorHandler(alError);
  bus.setTimeout(200);                   // ms por respuesta
  bus.begin(Serial1);
  escribir(ORDEN, REG_ORDEN, ORDEN_PARO);  // arranca siempre parado
}

void loop() {
  static uint32_t ultimo = 0, ultimaOrden = 0;
  static uint16_t ordenActual = ORDEN_PARO, consignaActual = 0;
  if (millis() - ultimo < 1000) return;
  ultimo = millis();
  bus.addRequest(LEER_SENSOR, SENSOR, READ_INPUT_REGISTER, REG_TEMP,
                 uint16_t(2));
  const bool permiso = digitalRead(PIN_PERMISO) == LOW;
  const bool sensorBien = fallosSeguidos < 3 && !isnan(temperatura);
  uint16_t orden = ORDEN_PARO, consigna = 0;
  if (permiso && sensorBien && temperatura >= T_ARRANQUE) {
    float f = HZ_MIN + (temperatura - T_ARRANQUE) * (HZ_MAX - HZ_MIN) /
                           (T_MAXIMA - T_ARRANQUE);
    f = constrain(f, HZ_MIN, HZ_MAX);
    orden = ORDEN_MARCHA;
    consigna = uint16_t(lroundf(f * 100));  // centésimas de Hz
  }
  // Se escribe al cambiar y, además, cada 5 s: así la vigilancia de
  // comunicación del variador lo para si el ESP32 deja de hablarle
  const bool refresco = millis() - ultimaOrden >= 5000;
  if (consigna != consignaActual || refresco)
    escribir(CONSIGNA, REG_CONSIGNA, consigna);
  if (orden != ordenActual || refresco) {
    escribir(ORDEN, REG_ORDEN, orden);
    ultimaOrden = millis();
  }
  ordenActual = orden;
  consignaActual = consigna;
  Serial.printf("T %.1f °C  HR %.1f %%  permiso %d  %s %.2f Hz\n",
                temperatura, humedad, permiso,
                orden == ORDEN_MARCHA ? "MARCHA" : "paro",
                consigna / 100.0f);
}
