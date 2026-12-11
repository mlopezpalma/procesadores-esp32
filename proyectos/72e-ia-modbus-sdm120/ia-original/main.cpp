// Maestro Modbus RTU con eModbus en ESP32-C6. Lee cada 5 s de un Eastron
// SDM120 (esclavo 1, funcion 04): tension (0x0000), corriente (0x0006) y
// potencia (0x000C), cada una como float IEEE 754 en dos registros con la
// palabra alta primero.
// UART1: RX GPIO6, TX GPIO7, DE/RE del MAX3485 en GPIO3 con el modo
// UART_MODE_RS485_HALF_DUPLEX de la propia UART. 2400 baudios 8N1.

#include <Arduino.h>
#include <ModbusClientRTU.h>

constexpr int PIN_RX = 6;
constexpr int PIN_TX = 7;
constexpr int PIN_DE_RE = 3;
constexpr uint32_t BAUDIOS = 2400;
constexpr uint8_t ESCLAVO = 1;
constexpr uint32_t PERIODO_LECTURA_MS = 5000;
constexpr uint32_t TIMEOUT_MS = 2000;

// Un token por magnitud, para distinguir las respuestas.
enum Magnitud : uint32_t { TENSION = 1, CORRIENTE = 2, POTENCIA = 3 };

ModbusClientRTU mb(Serial1);
uint32_t ultimo_ms = 0;

// Convierte dos registros (palabra alta primero) en un float IEEE 754.
float registros_a_float(uint16_t alto, uint16_t bajo) {
  uint32_t u = ((uint32_t)alto << 16) | bajo;
  float f;
  memcpy(&f, &u, sizeof(f));
  return f;
}

void alRespuesta(ModbusMessage respuesta, uint32_t token) {
  if (respuesta.size() < 3 + 4) return;
  uint16_t alto = (respuesta[3] << 8) | respuesta[4];
  uint16_t bajo = (respuesta[5] << 8) | respuesta[6];
  float valor = registros_a_float(alto, bajo);
  switch (token) {
    case TENSION:
      Serial.printf("Tension: %.2f V\n", valor);
      break;
    case CORRIENTE:
      Serial.printf("Corriente: %.3f A\n", valor);
      break;
    case POTENCIA:
      Serial.printf("Potencia: %.1f W\n", valor);
      break;
  }
}

void alError(Error error, uint32_t token) {
  Serial.printf("Error en magnitud %lu: codigo %02X %s\n",
                (unsigned long)token, (uint8_t)error,
                (const char *)mb.getErrorText(error).c_str());
}

void setup() {
  Serial.begin(115200);

  Serial1.begin(BAUDIOS, SERIAL_8N1, PIN_RX, PIN_TX);
  Serial1.setPins(-1, -1, -1, PIN_DE_RE);
  if (!Serial1.setMode(UART_MODE_RS485_HALF_DUPLEX)) {
    Serial.println("Error: setMode RS-485");
  }

  mb.onDataHandler(&alRespuesta);
  mb.onErrorHandler(&alError);
  mb.setTimeout(TIMEOUT_MS);
  mb.begin();
}

void loop() {
  if (millis() - ultimo_ms >= PERIODO_LECTURA_MS) {
    ultimo_ms = millis();
    // Una peticion por magnitud, cada una con su ficha (token) propia.
    mb.addRequest(TENSION, ESCLAVO, 0x04, 0x0000, 2);
    mb.addRequest(CORRIENTE, ESCLAVO, 0x04, 0x0006, 2);
    mb.addRequest(POTENCIA, ESCLAVO, 0x04, 0x000C, 2);
  }
  delay(10);
}
