// Capítulo 21, proyecto 21g — BNO055: el sensor lleva dentro un
// microcontrolador que fusiona acelerómetro, giróscopo y
// magnetómetro. El ESP32 solo lee la orientación ya calculada y el
// estado de calibración (0 = sin calibrar, 3 = calibrado).
#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_BNO055.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_SDA = 21, PIN_SCL = 22;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SDA = 8, PIN_SCL = 9;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_SDA = 12, PIN_SCL = 22;
#else  // C3 y C6: el 8 y el 9 son pines de arranque
constexpr int PIN_SDA = 6, PIN_SCL = 7;
#endif

Adafruit_BNO055 bno(55, 0x28, &Wire);

void setup() {
  Serial.begin(115200);
  delay(1000);
  Wire.begin(PIN_SDA, PIN_SCL, 100000);  // el BNO055 estira el reloj
  if (!bno.begin(OPERATION_MODE_NDOF)) {
    Serial.println("BNO055: no contesta en 0x28");
    while (true) delay(1000);
  }
  bno.setExtCrystalUse(true);  // si tu módulo lleva cristal de 32 kHz
}

void loop() {
  static uint32_t ultimo = 0;
  if (millis() - ultimo < 100) return;
  ultimo = millis();
  imu::Vector<3> e = bno.getVector(Adafruit_BNO055::VECTOR_EULER);
  imu::Quaternion q = bno.getQuat();
  uint8_t sis, giro, acel, mag;
  bno.getCalibration(&sis, &giro, &acel, &mag);
  Serial.printf("rumbo %6.1f  alabeo %6.1f  cabeceo %6.1f  "
                "q = (%.3f, %.3f, %.3f, %.3f)  cal S%u G%u A%u M%u\n",
                e.x(), e.y(), e.z(), q.w(), q.x(), q.y(), q.z(), sis,
                giro, acel, mag);
}
