# Prueba en placa — 25a-puente-h-mcpwm

## Material
- Placa ESP32, S3, C6 o H2 (S2 y C3 no tienen MCPWM).
- Módulo TB6612FNG (motor de 12 V) o DRV8833 (motor de hasta 10,8 V de VM; con el motor del libro, aliméntalo a 6 V).
- Motor de continua con reductora y **fuente aparte** para el motor (12 V y al menos 3 A para el TB6612). Nunca del pin de 5 V de la placa.
- Condensador electrolítico de 100 µF o más entre VM y GND, junto al módulo.
- Osciloscopio o analizador lógico (recomendado).

## Conexiones
| Señal | ESP32 | S3 | C6 | H2 |
|---|---|---|---|---|
| IN1 (AIN1) | GPIO18 | GPIO4 | GPIO18 | GPIO10 |
| IN2 (AIN2) | GPIO19 | GPIO5 | GPIO19 | GPIO11 |
| VCC lógica del módulo | 3V3 | 3V3 | 3V3 | 3V3 |
| GND (común con la fuente del motor) | GND | GND | GND | GND |

TB6612FNG: PWMA y STBY a 3,3 V (el PWM va por AIN1/AIN2). DRV8833: nSLEEP a 3,3 V si el módulo no lo lleva ya a nivel alto.

## Pasos
1. **Seguridad:** sujeta el motor; el eje gira y la reductora tiene mucho par. Con el eje bloqueado la corriente sube hasta V/R (6 A con el motor del libro a 12 V): no lo frenes con la mano a tope ni lo dejes bloqueado; el módulo se calienta.
2. Sin la fuente del motor, sube el programa y mira IN1 e IN2 con el osciloscopio: escribe `50`, `-50`, `f`, `l`, `d` y `D`.
3. Conecta la fuente del motor y repite: `30`, `100`, `-100` (la rampa invierte pasando por cero), `f` y `l`.
4. Escribe `a 0` (sin rampa) y luego `100`: el arranque es brusco. Vuelve a `a 100`.

## Debe verse
- `PWM 20000 Hz, 400 ticks por periodo` al arrancar.
- Con `50` y decaimiento lento (`d`): IN1 a 1 fijo e IN2 con un PWM de 20 kHz a nivel alto el 50 % del periodo. Con `D`: IN1 con PWM al 50 % e IN2 a 0.
- `f`: IN1 = IN2 = 1 (el motor se para en seco). `l`: IN1 = IN2 = 0 (se para despacio).
- El ciclo aplicado sube a 100 % por segundo hacia el objetivo. Con el mismo ciclo, el motor gira bastante más despacio con `D` que con `d` (pendiente de medir en placa).
