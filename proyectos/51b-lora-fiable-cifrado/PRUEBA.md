# Prueba en placa — 51b-lora-fiable-cifrado

## Material
- Las dos placas del 51a, con antena.
- `include/secretos.h` con la misma clave de 16 bytes en las dos.

## Conexiones
| Señal | Igual que el 51a |
|---|---|
| Radio LoRa | `radio_placa.h` |

## Pasos
1. Genera la clave con `python -c "import os; print(os.urandom(16).hex())"` y cópiala en las dos placas.
2. Graba las dos y abre los dos monitores serie.
3. Desconecta una placa un minuto y vuelve a conectarla.
4. Cambia un byte de la clave en una sola placa y regraba.

## Debe verse
- `Par aprendido: XX` y luego `-> sec N confirmada al intento 1`.
- Con la otra placa apagada: `sin confirmar tras 3 intentos`.
- Con claves distintas: `<- descartada: CRC o etiqueta GCM no válidos`.
- Proporción de confirmaciones al primer intento a distintas distancias: (pendiente de medir en placa).
