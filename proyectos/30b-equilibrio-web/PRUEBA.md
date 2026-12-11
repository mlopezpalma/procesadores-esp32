# Prueba en placa — 30b-equilibrio-web

## Material
- El robot de 30a, ya probado y equilibrando (ESP32, S3 o C6).
- Un móvil o un PC en la misma red WiFi.
- `include/secretos.h` con el nombre y la clave de la red (copia `secretos.ejemplo.h`).

## Conexiones
| Señal | ESP32 | S3 | C6 |
|---|---|---|---|
| Las de 30a | igual | igual | igual |

## Pasos
1. Sube el programa y apunta la IP que escribe el monitor serie (`# abre http://…`).
2. Pon el robot derecho: debe equilibrar aunque aún no hayas abierto la página.
3. Abre la dirección en el navegador. Mueve el deslizador `kda` hacia abajo y hacia arriba y observa la gráfica.
4. Mueve `v` a 0,2 y vuelve a 0. Apaga el router un momento: el robot debe seguir de pie.

## Debe verse
- La gráfica de θ (negro) y θref (gris) en vivo, y los valores de θ, v, u y el tiempo de cálculo.
- Al cambiar un deslizador, el comportamiento cambia al instante.
- Con la página abierta, el tiempo de cálculo y el equilibrio no empeoran: (pendiente de medir en placa).

**Seguridad:** las mismas que 30a. No pongas ganancias extremas con el robot en una mesa.
