// Plantilla de credenciales. Copia este archivo como secretos.h
// (que no se sube al repositorio) y rellena tus datos. Sin
// credenciales no hay servidor web: la carga de red son escaneos WiFi
// y las órdenes se dan por el puerto serie.
#pragma once
#define WIFI_SSID ""
#define WIFI_CLAVE ""
#define DESTINO_UDP "192.168.1.255"  // difusión de tu red local
#define PUERTO_UDP 5005
