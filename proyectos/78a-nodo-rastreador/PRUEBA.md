# Prueba en placa — 78a-nodo-rastreador

## Material
- ESP32-S3-DevKitC-1 con un módulo SX1262 de 868 MHz y su antena, un NEO-M8N con antena de parche y pila de respaldo, una batería LiPo de una celda con un LDO de bajo consumo, dos resistencias de 1 MΩ y un condensador de 100 nF; o una LilyGO T-Beam.
- Para LoRaWAN: el nodo registrado en The Things Network y `include/secretos.h` con sus claves y la geovalla. Una pasarela de 8 canales al alcance (la de TTN de tu zona o la tuya).
- Para el modo punto a punto (`*_p2p`): una placa con la pasarela de un canal del 51e y un broker Mosquitto.
- Un PC con Python para `rastreador.servidor` y `rastreador.mapa_vivo`, y el multímetro para medir la corriente en reposo.

## Conexiones
| Señal | ESP32-S3-DevKitC | T-Beam |
|---|---|---|
| SX1262 SCK / MISO / MOSI / NSS | GPIO12 / 13 / 11 / 10 | en la placa (SX1276) |
| SX1262 RESET / DIO1 / BUSY | GPIO4 / 5 / 6 | en la placa |
| TX del GPS → RX del ESP32 | GPIO17 | GPIO34 (en la placa) |
| RX del GPS ← TX del ESP32 | GPIO18 | GPIO12 (en la placa) |
| Divisor de la batería (1 MΩ + 1 MΩ, 100 nF) | GPIO1 | no: la mide el AXP |

## Pasos
1. Sube el entorno `esp32s3_sx1262` (o `esp32_tbeam`) con el GPS al aire libre o junto a una ventana. En el monitor serie, el primer arranque espera hasta 120 s el fijo; después, `# LoRaWAN: unión nueva` y `# enviado: … ms en el aire`.
2. En los siguientes despertares debe verse `# LoRaWAN: sesión en RTC` (sin unión nueva) y un fijo en pocos segundos (arranque en caliente).
3. Arranca `python -m rastreador.servidor --host localhost --valla <lat>,<lon>,<radio>` y, para TTN, el puente del 51d o una integración MQTT; para P2P, la pasarela 51e apuntando a tu broker.
4. Abre `web/rastreador/index.html` y `python -m rastreador.mapa_vivo`: la posición aparece en los dos mapas.
5. Sal de la geovalla con el nodo: debe llegar `rastreador/<dev>/alarma` con `salida` y la bandera de alarma en la siguiente posición.
6. Mide con el multímetro en serie con la batería la corriente durante el sueño.

## Debe verse
- Tiempo hasta el fijo en caliente: (pendiente de medir en placa).
- Corriente en reposo del nodo completo, frente a la calculada en el capítulo: (pendiente de medir en placa).
- Carga de un despertar con envío, con el INA219: (pendiente de medir en placa).
- Ningún despertar envía antes de que acabe el silencio del ciclo de trabajo (`motivo 1` en el monitor si toca y no puede).
