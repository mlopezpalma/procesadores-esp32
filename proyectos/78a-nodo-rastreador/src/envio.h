// Envío de la posición: LoRaWAN de clase A en TTN (por defecto) o LoRa
// punto a punto hacia la pasarela de un canal del 51e (-DMODO_P2P).
#pragma once
#include <Arduino.h>

bool iniciarEnvio();                 // radio y, en LoRaWAN, la sesión
// Envía la carga; devuelve el tiempo en el aire en ms, o -1 si falla.
int32_t enviar(const uint8_t* carga, size_t largo);
void dormirRadio();                  // la radio, en sleep
