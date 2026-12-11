# Prueba en placa — 56f-vendor-winusb

## Material
- ESP32-S3-DevKitC-1 o S2, dos cables USB. Python con `pyusb==1.3.1` y libusb.

## Conexiones
| Elemento | Conexión |
|---|---|
| Conector «UART» | PC (grabar y monitor) |
| Conector «USB» | PC (interfaz vendor) |

## Pasos
1. Linux: copia `repo/linux/99-esp32-usb-dispositivo.rules` a `/etc/udev/rules.d/`, recarga y entra en el grupo `plugdev`.
2. Graba por «UART» y enchufa «USB».
3. Windows: Administrador de dispositivos → «Dispositivos universales serie» debe mostrar «Vendor 56f» con controlador WinUSB, sin Zadig. En PowerShell: `Get-PnpDevice -FriendlyName "*56f*"`.
4. Desde `repo/python`: `python -m usbdisp.vendor led 1`, `estado`, `eco hola`, `caudal 65536`.

## Debe verse
- El LED RGB de la placa se pone verde con `led 1`.
- `estado` devuelve `{'t_ms': …, 'recibidos': …}`; `eco hola` imprime `hola`.
- El monitor imprime `montado=1 recibidos=…` cada 5 s.
- Caudal: (pendiente de medir en placa).
- Probado en: Windows (pendiente), Linux (pendiente), macOS (pendiente).
