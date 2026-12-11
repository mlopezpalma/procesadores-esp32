// Capítulo 72e — p25 corregido. Las líneas «CORREGIDO» son los
// cambios respecto a ia-original/main.cpp, el código de la IA.
// Maestro Modbus RTU con eModbus en ESP32-C6. Lee cada 5 s de un
// Eastron SDM120 (esclavo 1, funcion 04): tension (0x0000), corriente
// (0x0006) y potencia (0x000C), cada una como float IEEE 754 en dos
// registros con la palabra alta primero.
// UART1: RX GPIO6, TX GPIO7, DE/RE del MAX3485 en GPIO3 con el modo
// RS-485 semidúplex de la propia UART. 2400 baudios 8N1.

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

// CORREGIDO (no lo ve el compilador): el constructor recibe el pin
// de DE/RE (int8_t), no la UART. Con mb(Serial1), el operator bool()
// de HardwareSerial convertía Serial1 en «true», es decir, en el pin
// 1, y eModbus movía GPIO1. Aquí DE/RE lo mueve la UART: sin pin.
ModbusClientRTU mb;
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

// CORREGIDO: el texto del error lo da ModbusError (ModbusError.h);
// ModbusClientRTU no tiene getErrorText().
void alError(Error error, uint32_t token) {
  ModbusError e(error);
  Serial.printf("Error en magnitud %lu: codigo %02X %s\n",
                (unsigned long)token, (uint8_t)error, (const char *)e);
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
  mb.begin(Serial1);  // CORREGIDO: begin() necesita la UART
}

void loop() {
  if (millis() - ultimo_ms >= PERIODO_LECTURA_MS) {
    ultimo_ms = millis();
    // Una peticion por magnitud, cada una con su ficha propia.
    // CORREGIDO (no lo ve el compilador): addRequest() devuelve un
    // error si la cola está llena o los datos no valen; el original
    // lo ignoraba.
    const uint16_t dir[3] = {0x0000, 0x0006, 0x000C};
    for (uint32_t m = TENSION; m <= POTENCIA; m++) {
      Error err = mb.addRequest(m, ESCLAVO, READ_INPUT_REGISTER,
                                dir[m - 1], 2);
      if (err != SUCCESS) alError(err, m);
    }
  }
  delay(10);
}
