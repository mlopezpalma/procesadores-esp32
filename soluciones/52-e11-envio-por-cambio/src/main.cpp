// Capítulo 52, ejercicios 11 y 13: el 52a mejorado.
// Mide cada minuto, pero solo envía a la malla si la temperatura
// cambió más de 0,5 °C desde el último envío o si han pasado 6 horas.
// Contesta a «?temp» con la medida y a «?estado» con los segundos
// encendido y los mensajes enviados.
#include <Arduino.h>

// Pines: UART hacia el nodo y entrada analógica del divisor del NTC
#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_TX = 25, PIN_RX = 26, PIN_NTC = 34;
#elif CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_TX = 17, PIN_RX = 18, PIN_NTC = 1;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_TX = 10, PIN_RX = 11, PIN_NTC = 2;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_TX = 6, PIN_RX = 7, PIN_NTC = 3;
#else   // ESP32-C3
constexpr int PIN_TX = 4, PIN_RX = 5, PIN_NTC = 3;
#endif
constexpr uint32_t BAUDIOS = 38400;          // el del módulo serie
constexpr uint32_t MEDIDA_MS = 60UL * 1000;           // mide cada min
constexpr uint32_t MAXIMO_MS = 6UL * 3600 * 1000;      // envía cada 6 h
constexpr float UMBRAL_C = 0.5f;                       // o si cambia
// NTC 10 kΩ a 25 °C con B = 3950 K, abajo; 10 kΩ fija, arriba, a 3,3 V
constexpr float R_FIJA = 10000.0f, R25 = 10000.0f, BETA = 3950.0f;
constexpr float VCC_MV = 3300.0f;

HardwareSerial malla(1);
String linea;
uint32_t ultimoEnvio = 0, ultimaMedida = 0, envios = 0;
float ultimaEnviada = NAN;

// Modelo beta: 1/T = 1/T25 + ln(R/R25)/B, con T en kelvin
float temperaturaC() {
  uint32_t mv = 0;
  for (int i = 0; i < 16; i++) mv += analogReadMilliVolts(PIN_NTC);
  float v = mv / 16.0f;
  if (v < 1.0f || v > VCC_MV - 1.0f) return NAN;   // NTC suelto o corto
  float r = R_FIJA * v / (VCC_MV - v);
  float invT = 1.0f / 298.15f + logf(r / R25) / BETA;
  return 1.0f / invT - 273.15f;
}

void enviarMedida(float t) {
  char texto[40];
  snprintf(texto, sizeof texto, "T=%.1f C n=%lu", t,
           (unsigned long)envios++);
  ultimaEnviada = t;
  ultimoEnvio = millis();
  malla.print(texto);       // el nodo cierra el mensaje al callar
  Serial.printf("-> malla: %s\n", texto);
}

void atenderLinea(const String &l) {
  int dosPuntos = l.indexOf(": ");
  if (dosPuntos < 0) return;              // no es un mensaje de texto
  String quien = l.substring(0, dosPuntos);
  String texto = l.substring(dosPuntos + 2);
  Serial.printf("<- %s dice «%s»\n", quien.c_str(), texto.c_str());
  if (texto == "?temp") enviarMedida(temperaturaC());
  if (texto == "?estado") {
    char r[40];
    snprintf(r, sizeof r, "encendido %lus, %lu mensajes",
             (unsigned long)(millis() / 1000), (unsigned long)envios);
    malla.print(r);
  }
}

void setup() {
  Serial.begin(115200);
  malla.begin(BAUDIOS, SERIAL_8N1, PIN_RX, PIN_TX);
  analogReadResolution(12);
  delay(1500);
  Serial.printf("Nodo de sensores: UART %d/%d a %lu baudios\n", PIN_TX,
                PIN_RX, (unsigned long)BAUDIOS);
  enviarMedida(temperaturaC());                 // la primera, ya
}

void loop() {
  while (malla.available()) {
    char c = malla.read();
    if (c == '\n' || c == '\r') {
      if (linea.length()) atenderLinea(linea);
      linea = "";
    } else if (linea.length() < 240) {
      linea += c;
    }
  }
  if (millis() - ultimaMedida < MEDIDA_MS) return;
  ultimaMedida = millis();
  float t = temperaturaC();
  bool cambio = fabsf(t - ultimaEnviada) > UMBRAL_C;
  if (cambio || millis() - ultimoEnvio >= MAXIMO_MS) enviarMedida(t);
}
