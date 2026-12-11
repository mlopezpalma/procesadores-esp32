# PRUEBA — 45c-central

## Material
- Dos placas con BLE: una con 45b (con su LED) y otra con 45c.

## Conexiones
| Placa | Conexión |
|---|---|
| 45b | LED como en su PRUEBA.md |
| 45c | solo USB |

## Pasos
1. Graba 45b en una placa y 45c en la otra.
2. Abre el monitor de 45c.
3. Apaga 45b durante 10 s y vuelve a encenderla.

## Debe verse
- `Encontrado …, RSSI -NN dBm`, `Conectado`, `Lectura: NN,NN °C` y una `Notificación` por segundo.
- Cada 5 s `LED <- 1 (ok)` o `LED <- 0 (ok)`, y el LED de 45b cambia.
- Al apagar 45b: `Desconectado (0x08)` u otro motivo, y al volver, se reconecta sola.
