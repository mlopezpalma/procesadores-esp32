// Red del panel: WiFi, hora por NTP y MQTT (espMqttClient en su
// tarea del núcleo 0) o, sin red, una casa simulada.
#pragma once
#include <Arduino.h>

struct MensajeMqtt {      // lo que viaja de la red a la interfaz
  char tema[64];
  char carga[192];
};

void redIniciar(QueueHandle_t entrada);
void redPublicar(const char* tema, const char* carga);
const char* redEstado();
bool redHora(uint32_t* segundoDelDia, char* hhmm); // false: sin hora
