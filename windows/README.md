# Placas ESP32 en Windows 10 y 11 (capítulo 17)

Guía corta para que una placa ESP32 aparezca como puerto COM y para depurar por JTAG con OpenOCD. Las explicaciones completas están en el capítulo 17 del libro.

## 1. Saber qué chip USB tiene la placa

1. Enchufa la placa con un cable **de datos** (los de solo carga no tienen los hilos D+ y D−).
2. Abre el **Administrador de dispositivos** (tecla Windows + X → Administrador de dispositivos).
3. Busca la placa en **Puertos (COM y LPT)**. Si no está, mira en **Otros dispositivos**: un aviso amarillo significa que falta el controlador.
4. Botón derecho → **Propiedades** → **Detalles** → **Id. de hardware**. Verás algo como `USB\VID_10C4&PID_EA60`.

O bien, desde una consola con Python:

```
pip install pyserial==3.5
python buscar_esp32.py
```

| VID:PID | Chip | Controlador en Windows 10/11 |
|---|---|---|
| 10C4:EA60 | CP210x (Silicon Labs) | «CP210x USB to UART Bridge VCP», de la web de Silicon Labs |
| 1A86:7523 | CH340 (WCH) | CH341SER, de la web de WCH |
| 1A86:55D4 | CH9102 (WCH) | CH343SER, de la web de WCH |
| 0403:6001, 6010, 6014, 6015 | FTDI | VCP de FTDI (Windows Update suele instalarlo) |
| 303A:1001 | USB-Serial/JTAG (S3, C3, C6, H2) | `usbser.sys` de Windows, sin instalar nada |
| 303A:0002 | TinyUSB CDC (S2, S3) | `usbser.sys` de Windows, sin instalar nada |

Descarga los controladores solo de la web del fabricante del chip (Silicon Labs, WCH, FTDI). Las versiones concretas y si Windows Update las instala solas cambian con el tiempo: compruébalo en la página del fabricante.

## 2. El número de puerto COM

- Windows asigna un número nuevo a cada dispositivo según su VID, su PID y su número de serie. Un CP2102 con número de serie conserva el COM en cualquier puerto USB del PC. Un CH340, que no tiene número de serie, puede cambiar de COM al cambiar de conector.
- Para fijarlo: Propiedades del puerto → **Configuración de puerto** → **Opciones avanzadas** → **Número de puerto COM**.
- En `platformio.ini` puedes escribir `upload_port = COM7` y `monitor_port = COM7`.

## 3. JTAG integrado (S3, C3, C6 y H2) con OpenOCD

El USB-Serial/JTAG se presenta como un dispositivo compuesto: la parte serie usa `usbser.sys` y la parte JTAG necesita un controlador **WinUSB** para que OpenOCD pueda abrirla. Sin él, OpenOCD da errores `LIBUSB_ERROR_NOT_FOUND`.

**Camino de Espressif** (documentación de ESP-IDF 5.5, «Configure ESP32-S3 Built-in JTAG Interface»): en el instalador de herramientas de ESP-IDF 2.8 o posterior, marca el controlador «Espressif - WinUSB support for JTAG (ESP32-C3/S3)», o, sin reinstalar, en PowerShell:

```
.\idf-env.exe driver install --espressif
```

**Camino con Zadig** (si no usas el instalador de ESP-IDF):

1. Descarga Zadig de <https://zadig.akeo.ie/>.
2. Menú **Options** → **List All Devices**.
3. Elige la interfaz cuyo nombre dice **JTAG** y cuyo USB ID empieza por `303A 1001`. **No** elijas la interfaz del puerto serie: dejarías la placa sin COM. Compruébalo antes en el Administrador de dispositivos: la interfaz serie es la que ya tiene un COM.
4. Elige **WinUSB** y pulsa **Install Driver** (o **Replace Driver**).
5. En `platformio.ini`: `debug_tool = esp-builtin`.

Para la sonda ESP-Prog (FTDI FT2232, `0403:6010`), lo mismo con Zadig sobre el canal del JTAG; el otro canal es el puerto serie. Cuál es cuál está en la documentación de la ESP-Prog: compruébalo allí antes de cambiar el controlador.

Si cambias el controlador de la interfaz equivocada, vuelve atrás desde el Administrador de dispositivos: botón derecho → **Desinstalar el dispositivo**, marca «Eliminar el software de controlador» y desenchufa y enchufa la placa.

## 4. Síntomas habituales

| Síntoma | Causa probable | Remedio |
|---|---|---|
| No aparece nada al enchufar | Cable de solo carga o conector equivocado | Otro cable; en placas con dos conectores, prueba el otro |
| «Otros dispositivos» con aviso amarillo | Falta el controlador del CP210x, CH340 o CH9102 | Instálalo desde la web del fabricante |
| `could not open port 'COM7': PermissionError` | Otro programa tiene el puerto abierto (monitor serie, Arduino IDE, Cura…) | Ciérralo; solo un programa puede abrir un COM a la vez |
| El COM desaparece al reiniciar un S2 o S3 con TinyUSB | El USB lo crea el programa: al reiniciar, el dispositivo se va y vuelve | Normal; para grabar, entra en modo de descarga con BOOT + EN |
| OpenOCD: `LIBUSB_ERROR_NOT_FOUND` o `NOT_SUPPORTED` | La interfaz JTAG no tiene WinUSB | Zadig, apartado 3 |
| `A fatal error occurred: Failed to connect` | La placa no entra en modo de descarga | Mantén BOOT, pulsa y suelta EN, suelta BOOT y vuelve a grabar |
