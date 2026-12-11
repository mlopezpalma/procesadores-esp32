# PRUEBA — 40c El ESP32 como router (NAPT)

## Material
Placa con WiFi, router con Internet y un portátil o móvil.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| — | solo USB | solo USB | solo USB | solo USB | solo USB |

## Pasos
1. Crea `include/secretos.h` con tu red y una `AP_CLAVE`.
2. Sube el programa y espera a «NAPT activo».
3. Une el portátil a `placa-router` y abre una web, o `ping 1.1.1.1`.
4. Mide el caudal del portátil (por ejemplo, con un test de velocidad) y compáralo con el de la red de casa.

## Debe verse
- «STA: IP …, canal N; NAPT activo» y «AP: cliente 192.168.4.2».
- El portátil navega. Su caudal es menor que la mitad del de la red de casa (pendiente de medir en placa).
- Si apagas el router de casa: «STA: sin conexión; NAPT parado».
