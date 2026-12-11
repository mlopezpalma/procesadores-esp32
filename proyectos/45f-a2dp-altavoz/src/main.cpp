// Capítulo 45f — Altavoz Bluetooth: receptor A2DP (sink) con salida
// I2S a un amplificador MAX98357A. El móvil o el PC ven
// «Fabrica-Altavoz» como unos auriculares; el audio llega en SBC, el
// ESP32 lo decodifica a PCM de 16 bits y 44,1 kHz y lo saca por I2S.
// AVRCP: el título de la canción aparece en el monitor serie.
#include <Arduino.h>
#include "AudioTools.h"
#include "BluetoothA2DPSink.h"

// Los mismos pines del MAX98357A que en el capítulo de I2S.
constexpr int PIN_BCLK = 26;  // reloj de bit
constexpr int PIN_WS = 25;    // selección de canal (LRC)
constexpr int PIN_DOUT = 22;  // datos hacia DIN del MAX98357A

I2SStream i2s;
BluetoothA2DPSink a2dp(i2s);

void alCambiarConexion(esp_a2d_connection_state_t estado, void*) {
  Serial.printf("[A2DP] conexión: %s\n", a2dp.to_str(estado));
}

void alCambiarAudio(esp_a2d_audio_state_t estado, void*) {
  Serial.printf("[A2DP] audio: %s\n", a2dp.to_str(estado));
}

// AVRCP envía título, artista, álbum... como texto UTF-8.
void alMetadato(uint8_t id, const uint8_t* texto) {
  Serial.printf("[AVRCP] 0x%02x %s\n", id, (const char*)texto);
}

void setup() {
  Serial.begin(115200);
  auto cfg = i2s.defaultConfig(TX_MODE);
  cfg.pin_bck = PIN_BCLK;
  cfg.pin_ws = PIN_WS;
  cfg.pin_data = PIN_DOUT;
  i2s.begin(cfg);  // la frecuencia la fija luego el emisor

  a2dp.set_on_connection_state_changed(alCambiarConexion);
  a2dp.set_on_audio_state_changed(alCambiarAudio);
  a2dp.set_avrc_metadata_callback(alMetadato);
  a2dp.start("Fabrica-Altavoz");
  Serial.println("Esperando un móvil o un PC...");
}

// El audio lo mueven las tareas de la pila Bluetooth; loop() solo
// informa del estado cada 10 s.
uint32_t ultimoAviso = 0;
void loop() {
  if (millis() - ultimoAviso >= 10000) {
    ultimoAviso = millis();
    Serial.printf("[estado] conectado: %s\n",
                  a2dp.is_connected() ? "sí" : "no");
  }
  delay(10);  // cede la CPU; no retrasa el audio
}
