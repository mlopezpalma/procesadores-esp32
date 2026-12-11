// Plantilla de credenciales. Cópiala como secretos.h (no se sube).
// En AWS IoT Core: crea un «thing», descarga su certificado y su clave
// privada y la CA raíz (Amazon Root CA 1) y pégalos abajo. El punto de
// acceso («endpoint») está en la consola, en Configuración.
#pragma once
#define WIFI_SSID ""
#define WIFI_CLAVE ""
#define NUBE_HOST "xxxxxxxxxxxxxx-ats.iot.eu-west-1.amazonaws.com"
#define NUBE_PUERTO 8883
#define NUBE_ID "sensor1"          // en AWS, el nombre del thing
static const char NUBE_CA[] = R"PEM(
)PEM";
static const char NUBE_CERT[] = R"PEM(
)PEM";
static const char NUBE_CLAVE[] = R"PEM(
)PEM";
