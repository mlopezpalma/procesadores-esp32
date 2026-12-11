// Capítulo 22, proyecto 22d — HLK-LD2410 por UART, sin biblioteca.
// Al arrancar pone el radar en modo ingeniería (entrar en
// configuración, orden 0x0062, salir) y después decodifica cada trama
// con include/ld2410_trama.h: estado, distancias, energías y la
// energía de cada puerta de 0,75 m. «i» y «b» cambian de modo.
#include <Arduino.h>
#include "ld2410_trama.h"

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_RX = 26, PIN_TX = 27;  // RX del ESP32 ← TX del radar
#elif CONFIG_IDF_TARGET_ESP32S3 || CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_RX = 4, PIN_TX = 5;
#elif CONFIG_IDF_TARGET_ESP32S2
constexpr int PIN_RX = 18, PIN_TX = 17;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_RX = 6, PIN_TX = 7;
#else  // H2
constexpr int PIN_RX = 10, PIN_TX = 11;
#endif
constexpr uint32_t BAUDIOS = 256000;  // por defecto, según Hi-Link

ld2410::Lector lector;

static void enviarOrden(uint16_t palabra,
                        const uint8_t* valor = nullptr, int n = 0) {
  uint8_t trama[32];
  int lon = ld2410::orden(trama, palabra, valor, n);
  Serial1.write(trama, lon);
  Serial1.flush();
  uint32_t t0 = millis();               // espera la respuesta (ACK)
  while (millis() - t0 < 200)
    while (Serial1.available()) lector.meter(Serial1.read());
  Serial.printf("orden 0x%04X: %s\n", palabra,
                lector.ultimaRespuesta == palabra && lector.respuestaOk
                    ? "ACK" : "sin respuesta");
}

static void modo(bool ingenieria) {
  const uint8_t uno[2] = {0x01, 0x00};
  enviarOrden(0x00FF, uno, 2);           // entrar en configuración
  enviarOrden(ingenieria ? 0x0062 : 0x0063);
  enviarOrden(0x00FE);                   // salir de configuración
}

static void barras(const char* nombre, const uint8_t* e, int n) {
  Serial.printf("  %s", nombre);
  for (int k = 0; k <= n; k++) Serial.printf(" %3u", e[k]);
  Serial.println();
}

void setup() {
  Serial.begin(115200);
  Serial1.begin(BAUDIOS, SERIAL_8N1, PIN_RX, PIN_TX);
  delay(500);
  modo(true);
}

void loop() {
  if (Serial.available()) {
    char c = Serial.read();
    if (c == 'i' || c == 'b') modo(c == 'i');
  }
  while (Serial1.available()) {
    if (!lector.meter(Serial1.read())) continue;
    static uint32_t ultimo = 0;          // imprime 2 veces por segundo
    if (millis() - ultimo < 500) continue;
    ultimo = millis();
    const ld2410::Datos& d = lector.datos;
    static const char* const ESTADO[4] = {"nadie", "en movimiento",
                                          "en reposo", "ambos"};
    Serial.printf("%-13s mov %3u cm (%3u)  reposo %3u cm (%3u)\n",
                  ESTADO[d.estado & 3], d.distMov, d.energiaMov,
                  d.distRep, d.energiaRep);
    if (d.ingenieria) {
      Serial.println("  puerta      0   1   2   3   4   5   6   7   8");
      barras("movimiento", d.energiasMov, d.puertaMaxMov);
      barras("reposo    ", d.energiasRep, d.puertaMaxRep);
    }
  }
}
