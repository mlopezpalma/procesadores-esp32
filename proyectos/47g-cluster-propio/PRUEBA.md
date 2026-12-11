# Prueba en placa — 47g-cluster-propio

## Material
- Un C6 o H2 y un contacto reed (o la salida de pulsos de un contador de agua); un condensador de 100 nF.
- Zigbee2MQTT con un adaptador USB y el converter `repo/z2m/libro_contador.mjs`.

## Conexiones
| Señal | C6 | H2 |
|---|---|---|
| Reed (el otro extremo a GND) | GPIO2 | GPIO2 |
| 100 nF entre GPIO2 y GND | sí | sí |

## Pasos
1. Copia el converter en `external_converters/` de Z2M, activa `advanced.enable_external_js` y reinicia Z2M.
2. Abre la red en Z2M y sube el programa.
3. Acerca y aleja el imán, o pulsa BOOT, varias veces.
4. En Z2M, cambia `periodo` a 30 s y pulsa `puesta_a_cero`.

## Debe verse
- `Contador en la red (cluster 0xFC10)` y `pulsos = N (periodo 60 s)` en cada cambio.
- En Z2M, el dispositivo reconocido como «LibroContador» con `pulsos`, `periodo` y `puesta_a_cero`.
- El periodo nuevo en el monitor y el contador a cero tras la orden.
