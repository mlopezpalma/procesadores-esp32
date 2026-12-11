# PRUEBA — 40d Distancia con FTM

## Material
Dos placas con FTM (S2, S3, C3 o C6) y una cinta métrica.

## Conexiones
| Señal | S2 | S3 | C3 | C6 |
|---|---|---|---|---|
| Botón BOOT (respondedor) | GPIO0 | GPIO0 | GPIO9 | GPIO9 |

## Pasos
1. Copia `include/secretos.ejemplo.h` como `include/secretos.h` y pon una clave tuya.
2. Sube el mismo programa a las dos placas.
3. En la placa A, mantén BOOT pulsado mientras pulsas RESET: es el respondedor.
4. Pon la placa B a 1, 2, 5 y 10 m, con visión directa, y anota la media y la desviación de cada distancia.
5. Repite a 5 m con una persona en medio.

## Debe verse
- A: «respondedor FTM en el canal 1».
- B: líneas `d = … m  desv. … m  n = 20  RTT … ns`.
- La distancia medida tiene un error fijo (de calibración) y otro aleatorio: pendiente de medir en placa.
