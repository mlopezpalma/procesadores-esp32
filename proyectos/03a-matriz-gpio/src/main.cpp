// Capítulo 3 — La matriz GPIO.
// 1) Une con un cable los pines A y B. La UART1 transmite por A y
//    recibe por B; luego se intercambian los papeles sin tocar el
//    cable: la matriz GPIO lleva cada señal al pin que se le pida.
// 2) Mide cuántos ciclos cuesta cambiar un pin con digitalWrite()
//    y escribiendo directamente el registro del periférico GPIO.
#include <Arduino.h>
#include <esp_cpu.h>
#include <soc/gpio_reg.h>

// Dos pines libres de cada variante (ni flash, ni arranque, ni USB)
#if CONFIG_IDF_TARGET_ESP32
constexpr uint8_t PIN_A = 25, PIN_B = 26;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr uint8_t PIN_A = 6, PIN_B = 7;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr uint8_t PIN_A = 4, PIN_B = 5;
#else  // S2, S3 y C3
constexpr uint8_t PIN_A = 5, PIN_B = 6;
#endif
constexpr uint32_t BAUDIOS = 115200;
constexpr int VUELTAS = 1000;  // conmutaciones por medida

// Envía un texto por la UART1 y comprueba que vuelve igual
bool eco(uint8_t tx, uint8_t rx) {
  Serial1.end();
  Serial1.begin(BAUDIOS, SERIAL_8N1, rx, tx);  // orden: RX, TX
  const char *mensaje = "matriz GPIO";
  Serial1.print(mensaje);
  Serial1.flush();  // espera a que salga el último bit
  delay(5);
  String vuelta = Serial1.readString();
  Serial.printf("TX=GPIO%u RX=GPIO%u -> \"%s\" %s\n", tx, rx,
                vuelta.c_str(), vuelta == mensaje ? "OK" : "FALLO");
  return vuelta == mensaje;
}

// Ciclos medios por cambio de nivel con digitalWrite()
float ciclosDigitalWrite(uint8_t pin) {
  const uint32_t c0 = esp_cpu_get_cycle_count();
  for (int i = 0; i < VUELTAS; i++) {
    digitalWrite(pin, HIGH);
    digitalWrite(pin, LOW);
  }
  return float(esp_cpu_get_cycle_count() - c0) / (2 * VUELTAS);
}

// Ciclos medios por cambio escribiendo los registros W1TS y W1TC
float ciclosRegistro(uint8_t pin) {
  const uint32_t mascara = 1u << pin;  // válido para pines 0…31
  const uint32_t c0 = esp_cpu_get_cycle_count();
  for (int i = 0; i < VUELTAS; i++) {
    REG_WRITE(GPIO_OUT_W1TS_REG, mascara);  // pone a 1
    REG_WRITE(GPIO_OUT_W1TC_REG, mascara);  // pone a 0
  }
  return float(esp_cpu_get_cycle_count() - c0) / (2 * VUELTAS);
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Serial.printf("%s a %lu MHz\n", ESP.getChipModel(),
                (unsigned long)getCpuFrequencyMhz());
  Serial1.setTimeout(50);
  eco(PIN_A, PIN_B);  // A transmite, B recibe
  eco(PIN_B, PIN_A);  // mismas patas, papeles cambiados
  Serial1.end();

  pinMode(PIN_A, OUTPUT);  // el pin vuelve a ser un GPIO normal
  const float cdw = ciclosDigitalWrite(PIN_A);
  const float creg = ciclosRegistro(PIN_A);
  Serial.printf("digitalWrite: %.1f ciclos por cambio\n", cdw);
  Serial.printf("registro:     %.1f ciclos por cambio\n", creg);
  Serial.printf("Frecuencia máxima en el pin: %.2f MHz\n",
                getCpuFrequencyMhz() / (2 * creg));
}

void loop() {
  delay(1000);
}
