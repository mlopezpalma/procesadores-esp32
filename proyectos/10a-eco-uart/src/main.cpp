// Capítulo 10a — Eco entre dos UART de la misma placa.
// En los chips con tres UART (ESP32, S3), UART1 envía un mensaje a
// UART2 por un puente de cable y UART2 lo devuelve en mayúsculas.
// En los de dos (S2, C3, C6, H2), UART1 se habla a sí misma con un
// puente TX -> RX. El monitor (UART0) muestra el tiempo de ida y
// vuelta, los baudios reales y los errores de trama y de paridad.
#include <Arduino.h>
#include <soc/soc_caps.h>

// Pines del puente (ninguno de arranque, flash ni USB-JTAG)
#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_RX1 = 26, PIN_TX1 = 27;  // UART1
constexpr int PIN_RX2 = 32, PIN_TX2 = 33;  // UART2
#elif CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_RX1 = 4, PIN_TX1 = 5;    // UART1
constexpr int PIN_RX2 = 16, PIN_TX2 = 17;  // UART2
#elif CONFIG_IDF_TARGET_ESP32S2
constexpr int PIN_RX1 = 18, PIN_TX1 = 17;
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_RX1 = 4, PIN_TX1 = 5;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_RX1 = 6, PIN_TX1 = 7;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_RX1 = 10, PIN_TX1 = 11;
#endif

#if SOC_UART_HP_NUM > 2
#define DOS_UART 1                 // hay UART2 libre para el eco
#endif

constexpr uint32_t BAUDIOS = 115200;
volatile uint32_t erroresTrama = 0, erroresParidad = 0;

void contarError(hardwareSerial_error_t e) {
  if (e == UART_FRAME_ERROR) erroresTrama++;
  if (e == UART_PARITY_ERROR) erroresParidad++;
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Serial1.begin(BAUDIOS, SERIAL_8N1, PIN_RX1, PIN_TX1);
  Serial1.onReceiveError(contarError);
#ifdef DOS_UART
  Serial2.begin(BAUDIOS, SERIAL_8N1, PIN_RX2, PIN_TX2);
  Serial2.onReceiveError(contarError);
  Serial.println("Eco UART1 -> UART2 -> UART1");
#else
  Serial.println("Bucle UART1 TX -> UART1 RX");
#endif
  Serial.printf("Baudios pedidos %lu, reales %lu\n",
                (unsigned long)BAUDIOS,
                (unsigned long)Serial1.baudRate());
  Serial.println("Escribe un número para cambiar los baudios "
                 "solo de UART1");
}

void cambiarBaudios() {
  const long b = Serial.parseInt();
  if (b < 300) return;
  Serial1.updateBaudRate(b);
  Serial.printf("UART1 a %ld (reales %lu)\n", b,
                (unsigned long)Serial1.baudRate());
}

void loop() {
  static uint32_t n = 0;
  if (Serial.available()) cambiarBaudios();

  char msg[32];
  const int largo = snprintf(msg, sizeof msg, "hola %lu\n",
                             (unsigned long)n++);
  const uint32_t t0 = micros();
  Serial1.write(msg, largo);

#ifdef DOS_UART
  // UART2 devuelve en mayúsculas lo que recibe
  const uint32_t limite = millis() + 50;
  int pendientes = largo;
  while (pendientes > 0 && millis() < limite) {
    if (Serial2.available()) {
      Serial2.write(toupper(Serial2.read()));
      pendientes--;
    }
  }
#endif

  char eco[32] = {0};
  Serial1.setTimeout(50);
  const size_t leidos = Serial1.readBytesUntil('\n', eco, 31);
  const uint32_t t1 = micros();
  Serial.printf("enviado: %.*s  recibido: %s  (%u B, %lu µs)  "
                "errores trama/paridad: %lu/%lu\n",
                largo - 1, msg, eco, (unsigned)leidos,
                (unsigned long)(t1 - t0),
                (unsigned long)erroresTrama,
                (unsigned long)erroresParidad);
  delay(1000);
}
