# Prueba en placa — 01a-mide-la-cpu

## Material
- Una placa de cualquier variante y un cable USB de datos.

## Conexiones
| Pin | Conexión |
|---|---|
| — | Solo el cable USB |

## Pasos
1. Sube el entorno de la placa y abre el monitor a 115 200 baudios.
2. Pulsa EN y espera a la línea «Fin».
3. Apunta en la hoja de pruebas la tabla completa (MHz medida, ciclos por byte, µs por 4 KB y ciclos por término en float y double).

## Debe verse
- Una línea «Chip …, XTAL … MHz, APB … Hz».
- Una fila por cada frecuencia que admita el chip y «el chip no admite esta frecuencia» para las demás (al menos las que superan la frecuencia máxima: 240 MHz en C3 y C6; 240, 160 y 120 MHz en H2).
- La columna «medida» a menos del 1 % de la frecuencia pedida.
- Los ciclos por byte casi iguales en todas las frecuencias; los µs por bloque proporcionales a 1/f.
- El mismo CRC en todas las filas y π ≈ 3,1415 con float y ≈ 3,14154 con double (la serie de 20 000 términos tiene error ≈ 5·10⁻⁵).
- «Fin. CPU a N MHz» con la frecuencia de arranque.
