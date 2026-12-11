# Prueba en placa — 24b-ws2812

> **Seguridad.** Una tira de 60 LED puede pedir 3,6 A a 5 V. No la alimentes desde la placa ni desde el USB del ordenador. Comprueba la polaridad antes de encender: una tira al revés se estropea.

## Material
- Placa ESP32, S2, S3, C3, C6 o H2.
- Tira WS2812B de 60 LED, fuente de 5 V de al menos 2 A (4 A para probar blanco sin limitador).
- Condensador electrolítico de 1000 µF y ≥ 6,3 V en la entrada de la tira; resistencia de 330 Ω en serie con la línea de datos.
- Opcional: 74AHCT125 alimentado a 5 V para subir la señal de datos a 5 V. Polímetro o pinza amperimétrica.

## Conexiones
| Señal | ESP32 | S2 / S3 / C3 | C6 | H2 |
|---|---|---|---|---|
| PIN_DATOS → 330 Ω → DIN de la tira | GPIO18 | GPIO4 | GPIO18 | GPIO10 |
| GND de la tira y de la fuente de 5 V | GND común | GND común | GND común | GND común |

El +5 V de la tira va **solo** a la fuente de 5 V.

## Pasos
1. Sube el programa con la tira desconectada. Conecta primero las masas, después la fuente de 5 V y por último los datos.
2. Abre el monitor serie. Observa el arcoíris durante unos segundos.
3. Escribe `w` y mide la corriente de la fuente. Escribe `p 2000` y vuelve a medir. Termina con `p 500`.

## Debe verse
- Con el arcoíris y 1000 mA: `pedida 1860 mA  factor 0.52  enviada 1000 mA` (aprox.).
- Con `w`: `pedida 3660 mA  factor 0.26  enviada 1000 mA`.
- La corriente medida en la fuente, comparada con la estimada: pendiente de medir en placa. Si mides bastante menos, la regla de 20 mA por canal es conservadora para tu tira y puedes ajustar `MA_POR_CANAL`.
- Si los primeros LED parpadean o salen colores al azar, la señal de 3,3 V no basta: usa el 74AHCT125.
