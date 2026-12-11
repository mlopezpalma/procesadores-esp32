# PRUEBA — 39e WPA2-Enterprise (eduroam)

## Material
Una placa con WiFi y cobertura de eduroam (o de otra red WPA2-Enterprise), con tus credenciales, el certificado de la CA y el nombre del servidor RADIUS (te los da tu institución o cat.eduroam.org).

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| — | solo USB | solo USB | solo USB | solo USB | solo USB |

## Pasos
1. Crea `include/secretos.h` con la identidad anónima, el usuario, la clave, el método (PEAP o TTLS), el dominio y el PEM de la CA.
2. Sube el programa y abre el monitor.
3. Prueba después con un dominio equivocado (`EAP_DOMINIO = "otro.ejemplo"`).

## Debe verse
- «conectando a eduroam con PEAP/MSCHAPv2...» (o TTLS/PAP) y, en unos segundos, «conectada: IP …».
- Con el dominio equivocado **no** debe conectar (estado distinto de 3 cada 30 s). Si conecta igual, la comprobación del servidor no funciona: anótalo.
