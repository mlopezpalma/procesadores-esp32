// Plantilla de credenciales. Cópiala como secretos.h (que no se sube
// al repositorio) y rellena tus datos. Con WIFI_SSID vacío la placa
// mide, pinta y duerme, sin red.
#pragma once
#define WIFI_SSID ""
#define WIFI_CLAVE ""
#define MQTT_HOST "192.168.1.10"  // IP: sin DNS se ahorra tiempo
#define MQTT_PUERTO 1883
#define MQTT_USUARIO ""           // vacío: sin usuario
#define MQTT_CLAVE ""
// IP fija (vacía: DHCP). Fuera del rango del DHCP del router.
#define IP_FIJA ""                // p. ej. "192.168.1.60"
#define IP_PUERTA "192.168.1.1"
#define IP_MASCARA "255.255.255.0"
