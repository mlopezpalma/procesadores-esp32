# Prueba en placa — 03a-matriz-gpio

## Material
- Placa, cable USB y un cable de puente.
- Opcional: osciloscopio o analizador lógico.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| Pin A | GPIO25 | GPIO5 | GPIO5 | GPIO5 | GPIO6 | GPIO4 |
| Pin B | GPIO26 | GPIO6 | GPIO6 | GPIO6 | GPIO7 | GPIO5 |
| Puente | A con B | igual | igual | igual | igual | igual |

## Pasos
1. Pon el puente entre A y B, sube el entorno y abre el monitor; pulsa EN.
2. Repite sin el puente.
3. Opcional: con la sonda en el pin A, observa la ráfaga de conmutaciones al final.

## Debe verse
- Con puente: dos líneas «"matriz GPIO" OK», una con TX en A y otra con TX en B.
- Sin puente: dos líneas «FALLO» con texto vacío.
- Ciclos por cambio con `digitalWrite` mayores que con el registro; anótalos en la hoja de pruebas.
