# Prueba en placa — 42d-placas-coordinadas

## Material
- Dos o más placas (ESP32, S2, S3, C3 o C6, mezcladas) con un LED y 330 Ω cada una.
- Mosquitto en el PC, en la misma red.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| LED (ánodo, con 330 Ω a GND) | GPIO26 | GPIO18 | GPIO4 | GPIO4 | GPIO4 |
| Botón | BOOT (GPIO0) | BOOT (GPIO0) | BOOT (GPIO0) | BOOT (GPIO9) | BOOT (GPIO9) |

## Pasos
1. Crea `include/secretos.h`, sube el mismo programa a todas las placas y abre un monitor por placa.
2. En el PC: `mosquitto_sub -t 'libro/grupo/#' -v`.
3. Pulsa BOOT en cualquier placa varias veces.
4. Desenchufa la placa líder (la de identificador menor) y espera unos 15 s (1,5 × keep alive de 10 s).

## Debe verse
- `Miembros: N` en todas las placas al ir enchufándolas, y en `mosquitto_sub` una línea `libro/grupo/miembros/xxxxxx 1` por placa.
- Cada pulsación cambia la escena en todas: apagado, fijo, parpadeo. En parpadeo, los LED cambian a la vez, al ritmo de los `libro/grupo/tic` de la líder.
- Al desenchufar la líder: `Miembros: N−1 (xxxxxx sale)`, otra placa pasa a líder y el parpadeo sigue tras una pausa de hasta 15 s.
- Desfase entre los LED de dos placas: (pendiente de medir en placa).
