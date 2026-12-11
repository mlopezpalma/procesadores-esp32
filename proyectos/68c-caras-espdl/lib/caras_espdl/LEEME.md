# caras_espdl

Copia sin cambios de dos componentes de Espressif (licencia MIT, en LICENSE):

- `human_face_detect` 0.5.3 (`human_face_detect.hpp/.cpp`)
- `human_face_recognition` 0.3.4 (`human_face_recognition.hpp/.cpp`)

Origen: https://components.espressif.com (repositorio espressif/esp-dl, carpeta models/,
commit 17a7e66c9fe91912b4dcd9df799a0bb48455264d). Los modelos `.espdl` están en `../../data/modelos/`
y se suben a LittleFS con `pio run -t uploadfs`. La configuración que en ESP-IDF hace menuconfig
(Kconfig del componente) se pasa aquí con `build_flags` en `platformio.ini`.
