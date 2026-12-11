// Capítulo 11a — Escáner I2C
// Comprueba que SDA y SCL están en reposo a 1 (hay pull-up) y
// recorre las direcciones 0x08-0x77: las que contestan con ACK
// tienen un dispositivo. Repite la búsqueda cada 5 s.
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
constexpr uint32_t FREC_I2C = 100000;  // modo estándar, 100 kHz

// Pista sobre qué suele haber en cada dirección (no es seguro)
const char *pista(uint8_t dir) {
  switch (dir) {
    case 0x23: return "BH1750";
    case 0x27: return "LCD con PCF8574";
    case 0x29: return "VL53L0X";
    case 0x38: return "AHT20";
    case 0x3C: return "OLED SSD1306";
    case 0x44: return "SHT31";
    case 0x48: return "ADS1115";
    case 0x50: return "EEPROM 24Cxx";
    case 0x68: return "MPU6050 o DS3231";
    case 0x76: case 0x77: return "BME280 o BMP280";
    default: return "";
  }
}

void comprobarReposo() {
  // sin Wire: las líneas solo deben valer 1 gracias a la pull-up
  pinMode(PIN_SDA, INPUT);
  pinMode(PIN_SCL, INPUT);
  int sda = digitalRead(PIN_SDA), scl = digitalRead(PIN_SCL);
  Serial.printf("Reposo: SDA=%d SCL=%d\n", sda, scl);
  if (!sda || !scl) {
    Serial.println("Linea a 0: falta pull-up o bus bloqueado");
  }
}

void escanear() {
  int encontrados = 0;
  for (uint8_t dir = 0x08; dir <= 0x77; dir++) {
    Wire.beginTransmission(dir);         // solo la dirección
    uint8_t r = Wire.endTransmission();  // 0 = alguien hizo ACK
    if (r == 0) {
      Serial.printf("  0x%02X  %s\n", dir, pista(dir));
      encontrados++;
    } else if (r != 2) {                 // 2 = NACK: no hay nadie
      Serial.printf("  0x%02X  error %u\n", dir, r);
    }
  }
  Serial.printf("%d dispositivo(s)\n\n", encontrados);
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  comprobarReposo();
  Wire.begin(PIN_SDA, PIN_SCL, FREC_I2C);
  Wire.setTimeOut(20);  // ms; un bus bloqueado no cuelga el bucle
}

void loop() {
  Serial.println("Buscando dispositivos I2C...");
  uint32_t t0 = millis();
  escanear();
  Serial.printf("Barrido en %lu ms\n", (unsigned long)(millis() - t0));
  delay(5000);
}
