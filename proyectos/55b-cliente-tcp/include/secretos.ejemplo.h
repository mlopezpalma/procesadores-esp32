// Plantilla de credenciales. Cópiala como secretos.h (que no se sube
// al repositorio) y rellena tus datos. Con WIFI_SSID vacío el
// programa no intenta conectar por WiFi.
#pragma once
#define WIFI_SSID ""
#define WIFI_CLAVE ""
#define MODBUS_SERVIDOR "192.168.1.10"  // IP del equipo Modbus TCP
#define MODBUS_PUERTO 502               // 5020: esclavo simulado
#define MODBUS_UNIDAD 1                 // 1 = SDM120 simulado
