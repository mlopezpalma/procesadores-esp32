// Capítulo 24 — Relé y MOSFET de nivel lógico.
// PIN_RELE manda la base de un transistor (o la entrada de un módulo)
// que mueve la bobina de un relé de 5 V con diodo de rueda libre.
// PIN_TIRA manda la puerta de un AO3400A que conmuta una tira LED de
// 12 V con PWM del LEDC (5 kHz, 10 bits). Órdenes por el monitor serie:
//   r1 / r0   enciende o apaga el relé
//   b NN      brillo de la tira, 0-100 %, con fundido de 1 s
#include <Arduino.h>

#if CONFIG_IDF_TARGET_ESP32 || CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_TIRA = 18;  // puerta del MOSFET (100 ohm en serie)
constexpr int PIN_RELE = 19;  // base del transistor del relé
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_TIRA = 10;
constexpr int PIN_RELE = 11;
#else  // ESP32-S2, ESP32-S3 y ESP32-C3
constexpr int PIN_TIRA = 4;
constexpr int PIN_RELE = 5;
#endif

constexpr uint32_t FREC_PWM_HZ = 5000;    // sin parpadeo visible
constexpr uint8_t BITS_PWM = 10;          // 0-1023
constexpr uint32_t MAX_CICLO = (1u << BITS_PWM) - 1;
constexpr uint32_t FUNDIDO_MS = 1000;     // duración del fundido
constexpr uint32_t PAUSA_RELE_MS = 200;   // conmutaciones más lentas
                                          // que esto se ignoran

uint32_t cicloInicio = 0, cicloFinal = 0, tInicioFundido = 0;
uint32_t tUltimoRele = 0;
bool releEncendido = false;

// Brillo percibido (0-100 %) -> ciclo con gamma 2,2 (capítulo 5).
uint32_t cicloDeBrillo(int porCiento) {
  porCiento = constrain(porCiento, 0, 100);
  const float b = porCiento / 100.0f;
  return lroundf(powf(b, 2.2f) * MAX_CICLO);
}

void fijarRele(bool encender) {
  const uint32_t ahora = millis();
  if (ahora - tUltimoRele < PAUSA_RELE_MS) {
    Serial.println("Relé: demasiado seguido, orden ignorada");
    return;
  }
  tUltimoRele = ahora;
  releEncendido = encender;
  digitalWrite(PIN_RELE, encender ? HIGH : LOW);
  Serial.printf("Relé %s\n", encender ? "ENCENDIDO" : "apagado");
}

void pedirBrillo(int porCiento) {
  // El fundido parte del ciclo que haya ahora mismo.
  const uint32_t t = millis() - tInicioFundido;
  cicloInicio = (t >= FUNDIDO_MS)
      ? cicloFinal
      : cicloInicio + (int32_t(cicloFinal - cicloInicio) * int32_t(t))
                          / int32_t(FUNDIDO_MS);
  cicloFinal = cicloDeBrillo(porCiento);
  tInicioFundido = millis();
  Serial.printf("Tira: %d %% -> ciclo %lu de %lu\n", porCiento,
                (unsigned long)cicloFinal, (unsigned long)MAX_CICLO);
}

void actualizarFundido() {
  const uint32_t t = millis() - tInicioFundido;
  int32_t ciclo = cicloFinal;
  if (t < FUNDIDO_MS) {
    ciclo = cicloInicio + (int32_t(cicloFinal - cicloInicio) *
                           int32_t(t)) / int32_t(FUNDIDO_MS);
  }
  ledcWrite(PIN_TIRA, ciclo);  // núcleo 3.x: se escribe con el pin
}

void leerOrden() {
  static String linea;
  while (Serial.available()) {
    const char c = Serial.read();
    if (c != '\n' && c != '\r') { linea += c; continue; }
    linea.trim();
    if (linea == "r1") fijarRele(true);
    else if (linea == "r0") fijarRele(false);
    else if (linea.startsWith("b"))
      pedirBrillo(linea.substring(1).toInt());
    else if (linea.length()) Serial.println("Órdenes: r1, r0, b NN");
    linea = "";
  }
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  pinMode(PIN_RELE, OUTPUT);
  digitalWrite(PIN_RELE, LOW);   // relé apagado al arrancar
  if (!ledcAttach(PIN_TIRA, FREC_PWM_HZ, BITS_PWM)) {
    Serial.println("ledcAttach ha fallado");
  }
  ledcWrite(PIN_TIRA, 0);
  Serial.println("Listo. Órdenes: r1, r0, b NN (0-100)");
}

void loop() {
  leerOrden();
  actualizarFundido();
}
