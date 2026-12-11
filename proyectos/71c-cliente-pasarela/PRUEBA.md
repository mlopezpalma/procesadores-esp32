# Prueba en placa — 71c-cliente-pasarela

## Material
- Una placa con WiFi (ESP32, S2, S3, C3 o C6) y un pulsador.
- Un PC con `repo/python` y la pasarela (o la API simulada para probar sin clave).

## Conexiones
| Pulsador | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| Patilla 1 | GPIO27 | GPIO4 | GPIO4 | GPIO4 | GPIO2 |
| Patilla 2 | GND | GND | GND | GND | GND |

## Pasos
1. Sin clave: `python -m llm.api_simulada --puerto 8765 --clave sk-prueba` en un terminal y, en otro, `ANTHROPIC_API_KEY=sk-prueba ANTHROPIC_BASE_URL=http://127.0.0.1:8765 python -m llm.pasarela --config llm/pasarela.ejemplo.json --puerto 8080` (con clave real, sin la URL).
2. Rellena `include/secretos.h` con la IP del PC y el token `cambia-esto-1`, graba y abre el monitor.
3. Pulsa el botón. Después púlsalo cinco veces seguidas.
4. Cambia el token por otro y pulsa.

## Debe verse
- La respuesta escrita a trozos y `[… + … tokens · … $]`.
- Tras tres pulsaciones seguidas, `Límite de la pasarela: espera … s` (la ráfaga del ejemplo es de 3).
- Con el token cambiado, `HTTP 401: {"error": "token de dispositivo no válido"}`.
