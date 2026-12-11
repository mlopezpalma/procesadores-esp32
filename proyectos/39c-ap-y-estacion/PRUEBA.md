# PRUEBA — 39c Punto de acceso y estación a la vez

## Material
Una placa con WiFi (ESP32, S2, S3, C3 o C6), el router de casa y un móvil.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| — | solo USB | solo USB | solo USB | solo USB | solo USB |

## Pasos
1. Crea `include/secretos.h` con tu red y una `AP_CLAVE` de 8 caracteres o más.
2. Sube el programa y abre el monitor.
3. Desde el móvil, únete a la red `placa-XXXX` y abre `http://192.168.4.1`.
4. Anota el canal del router (en su página de configuración) y el que muestra la página.

## Debe verse
- «AP placa-XXXX en http://192.168.4.1», después «STA: IP …, canal N».
- Al unirse el móvil: «AP: se ha unido un cliente» y «AP: cliente con IP 192.168.4.2».
- La página muestra el AP en el **mismo canal** que el router, no en el 6 pedido.
