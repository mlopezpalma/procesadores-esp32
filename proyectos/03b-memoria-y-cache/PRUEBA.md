# Prueba en placa — 03b-memoria-y-cache

## Material
- Una placa de cualquier variante y un cable USB de datos.

## Conexiones
| Pin | Conexión |
|---|---|
| — | Solo el cable USB |

## Pasos
1. Sube el entorno de la placa y abre el monitor; pulsa EN.
2. Copia toda la salida en la hoja de pruebas.

## Debe verse
- El mapa de `soc.h` con los mismos rangos que la tabla del capítulo 3 (en C6 y H2, IRAM y DRAM iguales).
- `tablaFlash[]` y `cuentaFlash()` en flash y con «DMA:no»; `contador`, `tablaRam` y `local` en SRAM con «DMA:sí».
- En C6 y H2, los objetos de SRAM marcados «SRAM (I/D)».
- Segunda pasada de 4 KB con menos ciclos por byte que la primera; las dos sumas de cada pareja iguales.
- La función en flash más lenta que la de IRAM en la pasada 1 y parecida en la pasada 2.
