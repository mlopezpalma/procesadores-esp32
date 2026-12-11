// Capítulo 20, proyecto a — DHT22 y DS18B20 en el mismo programa.
// El DHT22 se lee cada 2,5 s (su hoja de datos pide 2 s entre
// lecturas). El DS18B20 va por el bus 1-Wire del capítulo 13 en
// modo asíncrono: se pide la conversión, el programa sigue y el dato
// se recoge cuando ha pasado el tiempo de conversión. Imprime CSV.
// Por el monitor serie: '9', '0', '1' o '2' cambian la resolución
// del DS18B20 a 9, 10, 11 o 12 bits.
#include <Arduino.h>
#include <DHT.h>
#include <DallasTemperature.h>
#include <OneWire.h>

// Pines de datos: ninguno es de arranque, de flash ni de USB-JTAG
#if CONFIG_IDF_TARGET_ESP32
constexpr uint8_t PIN_DHT = 4;      // DHT22, pull-up de 10 kΩ
constexpr uint8_t PIN_1WIRE = 25;   // DS18B20, pull-up de 4,7 kΩ
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr uint8_t PIN_DHT = 4;
constexpr uint8_t PIN_1WIRE = 5;
#elif CONFIG_IDF_TARGET_ESP32C3 || CONFIG_IDF_TARGET_ESP32H2
constexpr uint8_t PIN_DHT = 4;
constexpr uint8_t PIN_1WIRE = 5;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr uint8_t PIN_DHT = 2;      // en el C6, 4 y 5 son de arranque
constexpr uint8_t PIN_1WIRE = 3;
#endif
constexpr uint32_t PERIODO_DHT_MS = 2500;  // hoja de datos: >= 2 s

DHT dht(PIN_DHT, DHT22);
OneWire bus(PIN_1WIRE);
DallasTemperature ds(&bus);
DeviceAddress sonda;                // ROM de 64 bits (véase 1-Wire)
bool haySonda = false;
bool convirtiendo = false;
uint8_t resolucion = 12;
uint32_t tPeticion = 0;
float tSonda = NAN;                 // última lectura del DS18B20

void imprimirRom() {
  Serial.print("DS18B20 ROM:");
  for (uint8_t b : sonda) Serial.printf(" %02X", b);
  Serial.printf("  alimentación %s\n",
                ds.isParasitePowerMode() ? "parásita" : "por VDD");
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  dht.begin();
  ds.begin();
  ds.setWaitForConversion(false);   // no esperar dentro de la API
  haySonda = ds.getAddress(sonda, 0);
  if (haySonda) {
    ds.setResolution(sonda, resolucion);
    imprimirRom();
  } else {
    Serial.println("DS18B20: no contesta (¿pull-up de 4,7 kΩ?)");
  }
  Serial.println("ms,T_DHT22_C,HR_DHT22_pct,T_DS18B20_C,bits");
}

void atenderOrdenes() {
  if (!Serial.available()) return;
  char c = Serial.read();
  uint8_t bits = (c == '9') ? 9 : (c >= '0' && c <= '2') ? 10 + c - '0'
                                                         : 0;
  if (bits && haySonda) {
    resolucion = bits;
    ds.setResolution(sonda, resolucion);
    Serial.printf("# resolución %u bits: espera %d ms\n", bits,
                  ds.millisToWaitForConversion(bits));
  }
}

void loop() {
  static uint32_t tDht = 0;
  uint32_t ahora = millis();
  atenderOrdenes();

  // DS18B20: pedir, seguir trabajando y recoger el dato más tarde
  if (haySonda && !convirtiendo) {
    ds.requestTemperaturesByAddress(sonda);
    tPeticion = ahora;
    convirtiendo = true;
  }
  if (convirtiendo &&
      ahora - tPeticion >= ds.millisToWaitForConversion(resolucion)) {
    float t = ds.getTempC(sonda);
    tSonda = (t == DEVICE_DISCONNECTED_C) ? NAN : t;
    convirtiendo = false;
  }

  // DHT22: una trama de 40 bits cada 2,5 s
  if (ahora - tDht >= PERIODO_DHT_MS) {
    tDht = ahora;
    float hr = dht.readHumidity();
    float t = dht.readTemperature();
    if (isnan(hr) || isnan(t)) Serial.println("# DHT22: trama mala");
    Serial.printf("%lu,%.1f,%.1f,%.4f,%u\n", (unsigned long)ahora, t,
                  hr, tSonda, resolucion);
  }
}
