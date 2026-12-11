// Red: WiFi + MQTT (espMqttClient, en su propia tarea del núcleo 0)
// o, sin red, una casa simulada que contesta igual.
#pragma once
#include "casa.h"

void redIniciar(QueueHandle_t entrada);    // mensajes hacia la UI
void redOrdenar(int interruptor, bool encender);
const char* redEstado();
