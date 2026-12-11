// Capítulo 69, proyecto 69d — Palabra clave y órdenes de voz con ESP-SR
// en el ESP32-S3. WakeNet9 escucha «Hi, ESP»; después, MultiNet7
// (inglés) reconoce las órdenes de la tabla durante unos segundos.
// Los modelos no van en el programa: van en la partición «model»
// (srmodels.bin, que viene con el núcleo). El micrófono es el INMP441
// del capítulo 14, por I2S a 16 kHz y 16 bits, lo que piden WakeNet y
// MultiNet. La orden enciende o apaga un LED.
#include <Arduino.h>
#include "ESP_I2S.h"
#include "ESP_SR.h"

constexpr int PIN_BCLK = 5, PIN_WS = 6,
              PIN_DIN = 15;     // pines del cap. 14 en el S3
constexpr int PIN_LED = 4;      // LED con 330 Ω a GND
constexpr uint32_t FS = 16000;  // Hz

enum Orden { ENCENDER, APAGAR };
// Frases en inglés: MultiNet7 del núcleo es el modelo inglés (mn7_en).
static const sr_cmd_t ordenes[] = {
    {ENCENDER, "Turn on the light"},
    {ENCENDER, "Switch on the light"},
    {APAGAR, "Turn off the light"},
    {APAGAR, "Switch off the light"},
};

I2SClass i2s;

static void alEvento(sr_event_t evento, int id, int frase) {
  switch (evento) {
    case SR_EVENT_WAKEWORD:  // con un micrófono no hay canal
      Serial.println("Palabra clave: te escucho");
      ESP_SR.setMode(SR_MODE_COMMAND);
      break;
    case SR_EVENT_COMMAND:
      Serial.printf("Orden %d (frase %d): %s\n", id, frase,
                    id == ENCENDER ? "enciendo" : "apago");
      digitalWrite(PIN_LED, id == ENCENDER ? HIGH : LOW);
      ESP_SR.setMode(SR_MODE_WAKEWORD);  // vuelve a esperar «Hi, ESP»
      break;
    case SR_EVENT_TIMEOUT:
      Serial.println(
          "Nada en el plazo: vuelvo a esperar la palabra clave");
      ESP_SR.setMode(SR_MODE_WAKEWORD);
      break;
    default:
      break;
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_LED, OUTPUT);
  i2s.setPins(PIN_BCLK, PIN_WS, -1, PIN_DIN);
  i2s.setTimeout(1000);
  // INMP441: L/R a GND = canal izquierdo; 16 bits mono, como pide
  // ESP-SR
  i2s.begin(I2S_MODE_STD, FS, I2S_DATA_BIT_WIDTH_16BIT,
            I2S_SLOT_MODE_MONO, I2S_STD_SLOT_LEFT);
  ESP_SR.onEvent(alEvento);
  ESP_SR.begin(i2s, ordenes, sizeof(ordenes) / sizeof(ordenes[0]),
               SR_CHANNELS_MONO, SR_MODE_WAKEWORD, "M");
  Serial.println("Di «Hi, ESP» y después «turn on the light»");
}

void loop() { delay(100); }  // ESP-SR trabaja en sus tareas
