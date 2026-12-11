# Prueba en placa — 28d-encoder-as5600

> **Seguridad.** Sin riesgos eléctricos. No acerques el imán de neodimio a tarjetas ni relojes, y cuidado con los dedos: se pega con fuerza a superficies de hierro.

## Material
- Placa ESP32, S2, S3, C3, C6 o H2.
- Módulo AS5600 (a 3,3 V con VDD5V unida a VDD3V3) e imán diametral.

## Conexiones
| AS5600 | ESP32 | S2 / S3 | C3 / C6 | H2 |
|---|---|---|---|---|
| SDA | GPIO21 | GPIO8 | GPIO6 | GPIO12 |
| SCL | GPIO22 | GPIO9 | GPIO7 | GPIO22 |
| VCC | 3,3 V | 3,3 V | 3,3 V | 3,3 V |
| GND | GND | GND | GND | GND |
| DIR | GND | GND | GND | GND |

## Pasos
1. Con el imán quieto sobre el chip, sube el programa.
2. Gira el imán despacio una vuelta y después deprisa.
3. Aleja el imán y acércalo mucho.

## Debe verse
- `AS5600 presente` y `reposo: media …, sigma … cuentas (…°), … us por lectura` (pendiente de medir en placa).
- El ángulo bruto recorre 0–4095 en una vuelta; `vueltas` cuenta las vueltas.
- `imán bien`; al alejarlo, `muy débil` o `sin imán`; muy cerca, `muy fuerte`.
