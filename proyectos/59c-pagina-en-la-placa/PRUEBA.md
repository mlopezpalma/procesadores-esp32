# PRUEBA — 59c La página servida por la placa

## Material
Placa ESP32, S2, S3, C3 o C6; LED con 330 Ω; móvil o PC en la misma WiFi.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| Ánodo del LED (330 Ω en serie) | GPIO18 | GPIO18 | GPIO18 | GPIO7 | GPIO18 |

## Pasos
1. Crea `include/secretos.h`. En `repo/python`: `python -m web.empaquetar --comprobar` (si falla, sin `--comprobar`).
2. `pio run -e <entorno> -t uploadfs` y después `-t upload`.
3. Abre `http://placa.local` (o la IP del monitor) en dos navegadores; en uno, las herramientas de desarrollo → Red.
4. Recarga la página. Después, ábrela desde el PC: `http://localhost:8000/placa/?placa=<IP>` con `python -m http.server` en `repo/web`.

## Debe verse
- La temperatura interna y la gráfica cada segundo; «2 navegador(es)».
- En Red: `index.html` con `content-encoding: gzip` y un `etag`; al recargar, respuestas 304.
- La casilla LED enciende el LED en los dos navegadores.
- La página del PC funciona igual contra la placa.
