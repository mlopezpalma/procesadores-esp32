# PRUEBA — 40f Malla con painlessMesh

## Material
Tres placas con WiFi (de cualquier variante salvo el H2).

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| — | solo USB | solo USB | solo USB | solo USB | solo USB |

## Pasos
1. Copia `include/secretos.ejemplo.h` como `include/secretos.h` y pon una clave tuya.
2. Sube el mismo programa a las tres placas.
3. Abre el monitor de una de ellas.
4. Aleja una placa hasta que solo alcance a otra, no a la del monitor.

## Debe verse
- «soy el nodo …» y, en unos segundos, «topología: …» con los otros nodos.
- Cada 5 s, mensajes `de <nodo>: nodo … t=… s` de los otros dos.
- Al alejar una placa, sus mensajes siguen llegando a través de la intermedia (cambia la topología).
