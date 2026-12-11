// 59a — La placa por Web Serial. Manda una línea JSON por medida
// (tiempo, ADC del potenciómetro, milivoltios y LED) y obedece
// órdenes de texto: «LED 1», «LED 0», «PERIODO 200» e «INFO».
// El protocolo es el de web/serie/protocolo.js.
#include <Arduino.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_LED = 18;    // ánodo del LED (330 Ω a GND)
constexpr int PIN_POT = 34;    // cursor del potenciómetro, ADC1
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_LED = 18;
constexpr int PIN_POT = 1;
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_LED = 7;
constexpr int PIN_POT = 3;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_LED = 18;
constexpr int PIN_POT = 3;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_LED = 10;
constexpr int PIN_POT = 1;
#else
#error "Variante sin pines asignados"
#endif

constexpr uint32_t PERIODO_MIN = 20, PERIODO_MAX = 5000;  // ms
uint32_t periodo = 100;        // ms entre medidas
bool led = false;
char orden[32];                // línea que va llegando
size_t largo = 0;

void responder(const char* clave, const char* texto) {
  Serial.printf("{\"%s\":\"%s\"}\n", clave, texto);
}

void info() {
  Serial.printf("{\"chip\":\"%s\",\"periodo\":%lu}\n",
                ESP.getChipModel(), (unsigned long)periodo);
}

// Una orden completa, sin el \n. Las desconocidas se contestan
// con un error, para que la página sepa que llegaron.
void ejecutar(const char* o) {
  unsigned long v;
  if (strcmp(o, "LED 1") == 0 || strcmp(o, "LED 0") == 0) {
    led = o[4] == '1';
    digitalWrite(PIN_LED, led);
  } else if (sscanf(o, "PERIODO %lu", &v) == 1) {
    if (v < PERIODO_MIN || v > PERIODO_MAX) {
      responder("error", "periodo fuera de rango");
      return;
    }
    periodo = v;
    info();
  } else if (strcmp(o, "INFO") == 0) {
    info();
  } else {
    responder("error", "orden desconocida");
  }
}

// Lee lo que haya en el puerto sin esperar: nunca bloquea loop().
void leerOrdenes() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\r') continue;
    if (c == '\n') {
      orden[largo] = '\0';
      if (largo > 0) ejecutar(orden);
      largo = 0;
    } else if (largo < sizeof orden - 1) {
      orden[largo++] = c;
    } else {
      largo = 0;               // demasiado larga: se descarta
      responder("error", "orden demasiado larga");
    }
  }
}

void setup() {
  Serial.begin(115200);        // en el USB nativo da igual la velocidad
  pinMode(PIN_LED, OUTPUT);
  analogReadResolution(12);    // 0…4095
  info();
}

void loop() {
  static uint32_t ultima = 0;
  leerOrdenes();
  if (millis() - ultima >= periodo) {
    ultima = millis();
    Serial.printf("{\"t\":%lu,\"adc\":%u,\"mv\":%lu,\"led\":%d}\n",
                  (unsigned long)ultima, analogRead(PIN_POT),
                  (unsigned long)analogReadMilliVolts(PIN_POT), led);
  }
}
