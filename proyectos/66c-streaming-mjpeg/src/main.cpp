// Capítulo 66, proyecto 66c: streaming MJPEG por HTTP.
// Abre http://<IP>/ en el navegador o ejecuta ver_stream.py en el PC.
#include <Arduino.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif
#include "placa_camara.h"
#include "red.h"
#include "servidor_mjpeg.h"

bool servidorEnMarcha = false;
uint32_t ultimoInforme = 0;

void setup() {
  Serial.begin(115200);
  // VGA en JPEG con dos búferes: la cámara llena uno mientras se envía
  // el otro (modo continuo).
  if (iniciarCamara(PIXFORMAT_JPEG, FRAMESIZE_VGA, 2, 12) != ESP_OK) {
    return;
  }
  red::iniciar(WIFI_SSID, WIFI_CLAVE);
  if (strlen(WIFI_SSID) == 0) {
    Serial.println("Falta include/secretos.h con WIFI_SSID");
  }
}

void loop() {
  bool conectado = red::mantener();
  if (conectado && !servidorEnMarcha) {
    mjpeg::iniciar();
    servidorEnMarcha = true;
    Serial.printf("Abre http://%s/  (stream en :81/stream)\n",
                  WiFi.localIP().toString().c_str());
  }
  if (millis() - ultimoInforme > 5000) {
    ultimoInforme = millis();
    Serial.printf("fps del stream: %.1f\n", mjpeg::fps);
  }
  delay(20);
}
