// Capítulo 76, proyecto 76a: cámara inteligente en una XIAO ESP32S3
// Sense. Reparte el trabajo entre los dos núcleos:
//   núcleo 1  tarea «vision» (prioridad 5): captura, zonas, red y
//             decisión, cinco veces por segundo (vision.cpp);
//   núcleo 0  tarea «almacen» (3): JPEG, microSD y foto a MQTT;
//             tarea «red» (2): WiFi, NTP, MQTT, interruptor y LED;
//             servidor HTTP y tarea de espMqttClient.
// Entre núcleos solo viajan índices de búfer y avisos, por colas.
#include <Arduino.h>
#include "almacen.h"
#include "avisos.h"
#include "compartido.h"
#include "web.h"

bool iniciarVision();                    // vision.cpp

Foto fotos[N_FOTOS];
QueueHandle_t fotosLibres, fotosLlenas, colaAvisos;
Estado estado;

void setup() {
  Serial.begin(115200);
  delay(1000);
  fotosLibres = xQueueCreate(N_FOTOS, sizeof(int));
  fotosLlenas = xQueueCreate(N_FOTOS, sizeof(int));
  colaAvisos = xQueueCreate(8, sizeof(Aviso));
  for (int i = 0; i < N_FOTOS; i++) {
    fotos[i].pixeles = (uint8_t*)ps_malloc(ANCHO * ALTO);
    xQueueSend(fotosLibres, &i, 0);
  }
  avisos::iniciar();
  if (!almacen::iniciar())
    Serial.println("Sin microSD: las fotos solo van a MQTT y a la web");
  web::iniciar();
  if (!iniciarVision()) {
    Serial.println("La cámara o la red neuronal no arrancan");
    return;
  }
  Serial.println("# 76a en marcha");
}

void loop() {                            // loopTask no hace nada:
  vTaskDelay(pdMS_TO_TICKS(1000));       // todo va en las tareas
}
