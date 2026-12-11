// Plantilla de credenciales. Cópiala como secretos.h (que no se sube
// al repositorio) y rellena tus datos. Con WIFI_SSID vacío el
// programa avisa y no intenta conectar.
#pragma once
#define WIFI_SSID ""
#define WIFI_CLAVE ""
#define MQTT_HOST "192.168.1.10"  // IP o nombre del broker
#define MQTT_PUERTO 1883
// Con un broker que pide usuario (la base del capítulo de
// Infraestructura), descomenta: el usuario es el id de la placa,
// el que imprime al arrancar, para que la ACL le deje su rama.
// #define MQTT_USUARIO "a1b2c3"
// #define MQTT_CLAVE "clave-de-la-placa"
