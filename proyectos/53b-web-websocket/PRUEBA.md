# PRUEBA — 53b-web-websocket

## Material
- Una de las tres placas con Ethernet del 53a y un cable de red.
- Un navegador en un PC o un móvil de la misma red.

## Conexiones
| Placa | Entorno |
|---|---|
| WT32-ETH01 | `wt32eth01` |
| ESP32-POE | `esp32poe` |
| T-ETH-Lite | `tethlite` |

## Pasos
1. Graba y abre el monitor serie.
2. Abre la dirección que imprime (o `http://esp-cable.local/`) en dos navegadores a la vez.

## Debe verse
- `Abre http://192.168.…/` en el monitor y `WS: cliente N desde …` por cada pestaña.
- En la página, un JSON que cambia cada segundo con `clientes` igual al número de pestañas abiertas.
- «Ida y vuelta: … ms» cada 2 s (pendiente de medir en placa; compáralo con el mismo programa por WiFi).
