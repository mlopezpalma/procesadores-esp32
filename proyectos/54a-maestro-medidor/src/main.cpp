// Capítulo 54a — El ESP32 como maestro Modbus RTU con ModbusMaster.
// Lee cada 2 s un medidor de energía: un Eastron SDM120 por RS-485
// (flotantes de 32 bits, función 04) o un PZEM-004T v3.0 por su
// puerto serie TTL (enteros con escala, función 04). El transceptor
// RS-485 lleva DE y /RE al RTS de la UART1, en modo RS-485 semidúplex
// (como en el proyecto 10c): la UART gobierna DE sola.
#include <Arduino.h>
#include <ModbusMaster.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_RX = 26, PIN_TX = 27, PIN_DE = 25;
#elif CONFIG_IDF_TARGET_ESP32S2
constexpr int PIN_RX = 18, PIN_TX = 17, PIN_DE = 16;
#elif CONFIG_IDF_TARGET_ESP32S3 || CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_RX = 4, PIN_TX = 5, PIN_DE = 6;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_RX = 6, PIN_TX = 7, PIN_DE = 3;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_RX = 10, PIN_TX = 11, PIN_DE = 12;
#endif

// Elige el medidor. SDM120: 2400 baudios 8N1 y dirección 1 de
// fábrica (se cambian en el propio medidor). PZEM-004T: 9600 8N1.
#define USAR_SDM120 1
#if USAR_SDM120
constexpr uint32_t BAUDIOS = 2400;
constexpr uint8_t ESCLAVO = 1;
#else
constexpr uint32_t BAUDIOS = 9600;
constexpr uint8_t ESCLAVO = 1;   // la que tenga grabada (0xF8: única)
#endif

ModbusMaster medidor;
uint32_t buenas = 0, malas = 0;

// Dos registros (palabra alta primero) -> float IEEE 754
float aFloat(uint16_t alto, uint16_t bajo) {
  const uint32_t u = (uint32_t(alto) << 16) | bajo;
  float f;
  memcpy(&f, &u, sizeof f);
  return f;
}

bool leerFloat(uint16_t reg, float& valor) {
  const uint8_t r = medidor.readInputRegisters(reg, 2);
  if (r != medidor.ku8MBSuccess) {
    Serial.printf("  registro 0x%04X: error 0x%02X\n", reg, r);
    return false;
  }
  valor = aFloat(medidor.getResponseBuffer(0),
                 medidor.getResponseBuffer(1));
  return true;
}

void leerSDM120() {
  // Registros de entrada del SDM120 (manual de Eastron, V2.4)
  const uint16_t REG[] = {0x0000, 0x0006, 0x000C, 0x0046, 0x0048};
  const char* NOMBRE[] = {"V", "A", "W", "Hz", "kWh"};
  bool bien = true;
  for (int i = 0; i < 5; i++) {
    float v;
    if (leerFloat(REG[i], v)) Serial.printf("%10.3f %s", v, NOMBRE[i]);
    else bien = false;
  }
  Serial.println();
  bien ? buenas++ : malas++;
}

void leerPZEM() {
  // Los 10 registros de una vez (manual del PZEM-004T V3.0, 2.3);
  // los valores de 32 bits llevan la palabra baja primero
  const uint8_t r = medidor.readInputRegisters(0x0000, 10);
  if (r != medidor.ku8MBSuccess) {
    Serial.printf("PZEM: error 0x%02X\n", r);
    malas++;
    return;
  }
  auto reg = [](int i) { return medidor.getResponseBuffer(i); };
  auto u32 = [&](int i) {
    return (uint32_t(reg(i + 1)) << 16) | reg(i);
  };
  Serial.printf("%6.1f V %7.3f A %8.1f W %8lu Wh %5.1f Hz FP %.2f\n",
                reg(0) * 0.1f, u32(1) * 0.001f, u32(3) * 0.1f,
                (unsigned long)u32(5), reg(7) * 0.1f, reg(8) * 0.01f);
  buenas++;
}

void setup() {
  Serial.begin(115200);
  Serial1.begin(BAUDIOS, SERIAL_8N1, PIN_RX, PIN_TX);
  Serial1.setPins(-1, -1, -1, PIN_DE);      // RTS = DE y /RE
  if (!Serial1.setMode(UART_MODE_RS485_HALF_DUPLEX))
    Serial.println("¡No se pudo activar el modo RS-485!");
  medidor.begin(ESCLAVO, Serial1);
  Serial.printf("Maestro Modbus RTU: %lu baudios, esclavo %u\n",
                (unsigned long)BAUDIOS, ESCLAVO);
}

void loop() {
  static uint32_t ultimo = 0;
  if (millis() - ultimo < 2000) return;
  ultimo = millis();
  const uint32_t t0 = millis();
  USAR_SDM120 ? leerSDM120() : leerPZEM();
  Serial.printf("  (%lu ms; buenas %lu, malas %lu)\n",
                (unsigned long)(millis() - t0), (unsigned long)buenas,
                (unsigned long)malas);
}
