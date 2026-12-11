// Capítulo 11e — El ESP32 como esclavo I2C (dirección 0x28)
// Imita a un sensor con 16 registros de 8 bits:
//   0x00      identificador, siempre 0x5A
//   0x01      número de lecturas atendidas
//   0x02-0x05 millis() en little endian
//   0x08-0x0F libres: el maestro puede escribirlos
// El maestro escribe el número de registro y después lee o
// escribe, igual que con un sensor real (proyecto 11b).
#include <Arduino.h>
#include <Wire.h>

// Pines del bus I2C por variante: ninguno es pin de arranque,
// de la flash ni del USB-JTAG (Anexo A y variantes.json)
#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_SDA = 21;    // ESP32 DevKit
constexpr int PIN_SCL = 22;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SDA = 8;     // S2-Saola-1 y S3-DevKitC-1
constexpr int PIN_SCL = 9;
#elif CONFIG_IDF_TARGET_ESP32C3 || CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_SDA = 6;     // C3 y C6: 8 y 9 son de arranque
constexpr int PIN_SCL = 7;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_SDA = 12;    // H2-DevKitM-1
constexpr int PIN_SCL = 22;
#endif
constexpr uint8_t DIR_ESCLAVO = 0x28;
constexpr size_t NREG = 16;

volatile uint8_t regs[NREG] = {0x5A};
volatile uint8_t puntero = 0;        // registro actual
volatile bool escrito = false;       // aviso para loop()

void actualizarTiempo() {
  uint32_t t = millis();
  for (int i = 0; i < 4; i++) regs[2 + i] = t >> (8 * i);
}

// Copia los registros desde el puntero hasta el final
size_t respuesta(uint8_t *buf) {
  actualizarTiempo();
  size_t n = NREG - puntero;
  for (size_t i = 0; i < n; i++) buf[i] = regs[puntero + i];
  regs[1]++;
  return n;
}

// El maestro ha escrito: 1.er byte = registro, resto = datos
void alRecibir(int n) {
  if (n < 1) return;
  puntero = Wire.read() % NREG;
  while (Wire.available()) {
    uint8_t v = Wire.read();
    if (puntero >= 0x08) {
      regs[puntero] = v;
      escrito = true;
    }
    puntero = (puntero + 1) % NREG;
  }
#if CONFIG_IDF_TARGET_ESP32
  // El ESP32 clásico no estira SCL mientras prepara la respuesta:
  // hay que dejarla cargada antes de que el maestro la pida.
  uint8_t buf[NREG];
  Wire.slaveWrite(buf, respuesta(buf));
#endif
}

// El maestro quiere leer (el resto de variantes retienen SCL
// a 0 mientras se ejecuta esta función)
void alPedir() {
#if !CONFIG_IDF_TARGET_ESP32
  uint8_t buf[NREG];
  Wire.write(buf, respuesta(buf));
#endif
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Wire.onReceive(alRecibir);
  Wire.onRequest(alPedir);
  // con dirección propia: modo esclavo (frecuencia 0 = por defecto)
  bool ok = Wire.begin(DIR_ESCLAVO, PIN_SDA, PIN_SCL, 0);
  Serial.printf("Esclavo 0x%02X: %s\n", DIR_ESCLAVO, ok ? "sí" : "no");
}

void loop() {
  if (escrito) {
    escrito = false;
    Serial.print("Registros 0x08-0x0F:");
    for (int i = 8; i < 16; i++) Serial.printf(" %02X", regs[i]);
    Serial.println();
  }
  delay(10);
}
