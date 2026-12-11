// Capítulo 11d — Recuperar un bus I2C bloqueado
// 1. Provoca el bloqueo: lee a mano (bit a bit) el WHO_AM_I de un
//    MPU6050 y abandona la lectura justo después del ACK, como si
//    el maestro se reiniciara. El esclavo queda con SDA a 0.
// 2. Comprueba que Wire ya no puede hablar con nadie.
// 3. Libera el bus: hasta nueve pulsos de SCL y un STOP a mano.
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
constexpr uint8_t DIR_MPU = 0x68;
constexpr uint32_t MEDIO_US = 5;     // medio periodo: 100 kHz

// Línea de drenador abierto: 0 = tirar a 0, 1 = soltar
void linea(int pin, int nivel) {
  digitalWrite(pin, nivel);
  delayMicroseconds(MEDIO_US);
}

void bloquearBus() {
  Wire.beginTransmission(DIR_MPU);
  Wire.write(0x75);                  // puntero a WHO_AM_I (0x68)
  Wire.endTransmission();
  Wire.end();                        // a partir de aquí, a mano
  pinMode(PIN_SDA, OUTPUT_OPEN_DRAIN);
  pinMode(PIN_SCL, OUTPUT_OPEN_DRAIN);
  linea(PIN_SDA, 0);                 // START
  linea(PIN_SCL, 0);
  uint8_t b = (DIR_MPU << 1) | 1;    // dirección + lectura
  for (int k = 7; k >= -1; k--) {    // 8 bits + el ACK (k = -1)
    linea(PIN_SDA, k >= 0 ? (b >> k) & 1 : 1);
    linea(PIN_SCL, 1);
    linea(PIN_SCL, 0);
  }
  // el esclavo ya pone el bit 7 de 0x68 (un 0) en SDA: y se queda
  pinMode(PIN_SCL, INPUT_PULLUP);
  pinMode(PIN_SDA, INPUT_PULLUP);
}

// Devuelve true si SDA queda libre (a 1)
bool recuperarBus() {
  pinMode(PIN_SDA, INPUT_PULLUP);
  pinMode(PIN_SCL, OUTPUT_OPEN_DRAIN);
  digitalWrite(PIN_SCL, 1);
  int pulsos = 0;
  while (digitalRead(PIN_SDA) == 0 && pulsos < 9) {
    linea(PIN_SCL, 0);               // el esclavo saca su bit...
    linea(PIN_SCL, 1);               // ...y lo da por leído
    pulsos++;
  }
  // STOP: SDA sube mientras SCL está a 1
  pinMode(PIN_SDA, OUTPUT_OPEN_DRAIN);
  linea(PIN_SCL, 0);
  linea(PIN_SDA, 0);
  linea(PIN_SCL, 1);
  linea(PIN_SDA, 1);
  pinMode(PIN_SDA, INPUT_PULLUP);
  pinMode(PIN_SCL, INPUT_PULLUP);
  Serial.printf("  %d pulsos de reloj\n", pulsos);
  return digitalRead(PIN_SDA) == 1;
}

bool hayMPU() {
  Wire.beginTransmission(DIR_MPU);
  return Wire.endTransmission() == 0;
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Wire.begin(PIN_SDA, PIN_SCL, 100000);
  Wire.setTimeOut(20);
  Serial.printf("1. MPU6050 presente: %d\n", hayMPU());

  bloquearBus();
  Serial.printf("2. SDA tras el corte: %d\n", digitalRead(PIN_SDA));
  Wire.begin(PIN_SDA, PIN_SCL, 100000);
  Serial.printf("   MPU6050 presente: %d\n", hayMPU());

  Wire.end();
  bool libre = recuperarBus();
  Serial.printf("3. Bus libre: %d\n", libre);
  Wire.begin(PIN_SDA, PIN_SCL, 100000);
  Serial.printf("   MPU6050 presente: %d\n", hayMPU());
}

void loop() {}
