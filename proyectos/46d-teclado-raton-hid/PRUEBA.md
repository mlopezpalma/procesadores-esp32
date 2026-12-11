# PRUEBA — 46d-teclado-raton-hid

## Material
- Placa con BLE; un anfitrión: PC con Windows, Linux o macOS, móvil Android o iPhone/iPad.

## Conexiones
| Elemento | Conexión |
|---|---|
| Placa | USB; se usa el botón BOOT |

## Pasos
1. Graba y abre el monitor.
2. Empareja «Fabrica-Teclado» desde los ajustes de Bluetooth del anfitrión (Windows: Configuración → Bluetooth y dispositivos → Agregar dispositivo → Bluetooth).
3. Abre un editor de texto en el anfitrión y pulsa BOOT.
4. En el monitor: `t prueba 123`, `m 50 0`, `c`.

## Debe verse
- `Cifrado: sí, vinculado: sí` al emparejar.
- En el editor: `Hola desde ESP32` y un salto de línea; luego `prueba 123`.
- El puntero se mueve 50 píxeles a la derecha (según la aceleración del sistema) y hace clic.
- Probado en: Windows (pendiente), Linux (pendiente), macOS (pendiente), Android (pendiente), iOS (pendiente).
