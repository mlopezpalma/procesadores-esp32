# PRUEBA — 15c-analizador-listen-only

## Material
- Tres placas y tres SN65HVD230: dos con 15a y una con 15c (el analizador no da ACK, así que hacen falta dos nodos normales).

## Conexiones
| Pin del módulo SN65HVD230 | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| 3V3 | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND | GND | GND |
| CTX | 21 | 9 | 4 | 4 | 2 | 0 |
| CRX | 22 | 10 | 5 | 5 | 3 | 1 |
| CANH, CANL | a los de la otra placa | | | | | |

El analizador se conecta en medio del bus, sin resistencia de 120 Ω propia (quítala si su módulo la trae).

## Pasos
1. Carga 15a en dos placas y 15c en la tercera.
2. Abre el monitor del analizador.
3. Opcional: compara con `candump` en Linux si tienes un adaptador USB-CAN.

## Debe verse
- `Escuchando a 500000 bit/s en RX=GPIO..`.
- Líneas `(t) can0 1XX#NN000000` de los dos nodos, alternadas.
- Cada 5 s, `# 4.0 tramas/s, carga del bus >= …%`: con dos nodos a 2 tramas/s cada uno, la carga es muy baja (pendiente de medir en placa).
