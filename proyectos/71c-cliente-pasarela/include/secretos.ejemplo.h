// Plantilla. Cópiala como secretos.h (que no se sube al
// repositorio). La placa NO lleva la clave de la API: lleva un token
// de dispositivo que da de alta la pasarela (pasarela.json) y que se
// revoca allí si la placa se pierde.
#pragma once
#define WIFI_SSID ""
#define WIFI_CLAVE ""
#define PASARELA_HOST "192.168.1.10"  // PC o servidor de la pasarela
#define PASARELA_PUERTO 8080
#define DISPOSITIVO_TOKEN "cambia-esto-1"
