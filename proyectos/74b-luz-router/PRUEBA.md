# Prueba en placa — 74b-luz-router

## Material
- ESP32-C6 (o H2), MOSFET AO3400A (o uno de nivel lógico equivalente), resistencias de 100 Ω y 100 kΩ, tira LED de 12 V, fuente de 12 V y convertidor de 12 V a 5 V.
- Sin tira, un LED con 330 Ω en el mismo pin sirve para probar la lógica.

## Conexiones
| Señal | C6 | H2 |
|---|---|---|
| Puerta del MOSFET (por 100 Ω; 100 kΩ a GND) | 18 | 22 |
| Botón (BOOT de la placa) | 9 | 9 |

## Pasos
1. Borra la flash, sube el programa y comprueba que el botón enciende y apaga la tira sin red.
2. Abre la red con `python -m domotica.instalar`; la luz se une como router y se llama `dormitorio/luz`.
3. Desde la web de Zigbee2MQTT o con `python -m zigbee.z2m poner dormitorio/luz state=ON brightness=10`, regula el brillo.
4. Quita la alimentación con la luz encendida al 50 % y vuelve a ponerla.

## Debe verse
- `En la red; luz …` en el monitor y la luz en Zigbee2MQTT como `Router`.
- Los niveles bajos suben de forma suave (gamma 2,2).
- Tras el corte, la luz vuelve sola al 50 %.
- El MOSFET apenas templado con la tira a plena potencia (pendiente de medir en placa).
