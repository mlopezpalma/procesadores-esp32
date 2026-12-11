// Capítulo 27e — Servos serie Feetech STS (STS3215 y similares).
// Todos los servos cuelgan del mismo hilo de datos (bus semidúplex
// TTL, 1 Mbaudio). Un búfer triestado (74HC126 para TX, 74HC125 para
// RX) separa los dos sentidos; su habilitación la mueve el pin RTS de
// la UART en modo RS-485 semidúplex, como el DE del capítulo 10: el
// ESP32 no oye su eco y nadie pisa la respuesta del servo.
// Busca servos con ID 1…12, lee de cada uno posición, velocidad,
// carga, tensión, temperatura y corriente, y mueve el que se pida.
// Órdenes: p 1 2048  (servo 1 a la mitad de la vuelta)
#include <Arduino.h>
#include <SCServo.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_RX = 18, PIN_TX = 19, PIN_DIR = 23;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_RX = 17, PIN_TX = 18, PIN_DIR = 16;
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_RX = 6, PIN_TX = 7, PIN_DIR = 3;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_RX = 10, PIN_TX = 11, PIN_DIR = 21;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_RX = 4, PIN_TX = 5, PIN_DIR = 13;
#endif

constexpr uint32_t BAUDIOS = 1000000;   // por defecto en los STS
constexpr int ID_MAX = 12;

SMS_STS bus;
uint8_t ids[ID_MAX];
int nServos = 0;

void buscar() {
  nServos = 0;
  for (int id = 1; id <= ID_MAX; id++)
    if (bus.Ping(id) == id) ids[nServos++] = id;
  Serial.printf("%d servos en el bus\n", nServos);
}

void informe(uint8_t id) {
  const uint32_t t0 = micros();
  if (bus.FeedBack(id) < 0) {         // lee 15 bytes de golpe
    Serial.printf("ID %u: sin respuesta\n", id);
    return;
  }
  const uint32_t dt = micros() - t0;
  // ID -1: se decodifica lo que ya trajo FeedBack, sin otra trama
  const int pos = bus.ReadPos(-1);    // 0…4095 por vuelta
  Serial.printf("ID %u pos=%d (%.1f°) v=%d carga=%.1f%% %.1f V "
                "%d °C I=%d  [%lu us]\n", id, pos, pos * 360.0f / 4096,
                bus.ReadSpeed(-1), bus.ReadLoad(-1) / 10.0f,
                bus.ReadVoltage(-1) / 10.0f, bus.ReadTemper(-1),
                bus.ReadCurrent(-1), (unsigned long)dt);
}

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(20);
  delay(1500);
  Serial1.begin(BAUDIOS, SERIAL_8N1, PIN_RX, PIN_TX);
  Serial1.setPins(-1, -1, -1, PIN_DIR);   // RTS = habilitación TX
  if (!Serial1.setMode(UART_MODE_RS485_HALF_DUPLEX))
    Serial.println("¡No se pudo activar el modo semidúplex!");
  bus.pSerial = &Serial1;
  buscar();
}

void loop() {
  static uint32_t t = 0;
  if (millis() - t >= 1000) {
    t = millis();
    for (int i = 0; i < nServos; i++) informe(ids[i]);
  }
  if (!Serial.available()) return;
  String l = Serial.readStringUntil('\n');
  int id, pos;
  if (sscanf(l.c_str(), "p %d %d", &id, &pos) == 2) {
    // velocidad 1500 pasos/s; aceleración 50 en unidades del servo
    bus.WritePosEx(id, constrain(pos, 0, 4095), 1500, 50);
    Serial.printf("ID %d -> %d\n", id, pos);
  } else if (l.startsWith("b")) {
    buscar();
  }
}
