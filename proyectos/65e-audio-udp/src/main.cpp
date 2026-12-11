// Capítulo 65, proyecto 65e — Audio por WiFi: el INMP441 a 16 kHz se
// envía al PC por UDP en paquetes de 256 muestras de 16 bits (16 ms),
// con una cabecera de 8 bytes: «EA», número de secuencia y fs. El
// programa python/dsp/receptor_audio.py lo reproduce, detecta los
// paquetes perdidos y dibuja el espectrograma. Caudal: 33 KB/s.
#include <Arduino.h>
#include <WiFi.h>
#include <WiFiUdp.h>
#include "pines.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

constexpr uint32_t FS = 16000;
constexpr int N = 256;                    // muestras por paquete
struct __attribute__((packed)) Paquete {
  char marca[2] = {'E', 'A'};
  uint16_t secuencia = 0;                 // little endian, como el PC
  uint32_t fs = FS;
  int16_t muestra[N];
};
audio::Cadena cadena;
WiFiUDP udp;
Paquete paq;
float x[N];

void setup() {
  Serial.begin(115200);
  if (!cadena.inicia(PINES, FS, 4, N)) Serial.println("Sin I2S");
  WiFi.begin(WIFI_SSID, WIFI_CLAVE);
  while (WiFi.status() != WL_CONNECTED) delay(200);
  WiFi.setSleep(false);                   // sin ahorro: menos huecos
  Serial.printf("Enviando a %s:%u desde %s\n", PC_IP, PC_PUERTO,
                WiFi.localIP().toString().c_str());
}

void loop() {                             // el ritmo lo marca el I2S
  cadena.lee(x, N);
  for (int i = 0; i < N; i++) {
    const float v = constrain(x[i] * 8.0f, -1.0f, 1.0f);  // +18 dB
    paq.muestra[i] = (int16_t)lrintf(v * 32767.0f);
  }
  udp.beginPacket(PC_IP, PC_PUERTO);
  udp.write((const uint8_t*)&paq, sizeof(paq));
  udp.endPacket();
  paq.secuencia++;
}
