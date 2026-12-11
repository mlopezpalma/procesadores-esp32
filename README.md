# Procesadores digitales con ESP32 — código del libro

Código de *Procesadores digitales con ESP32* (cinco tomos), de M López Palma y Manel Lamich. Licencia MIT (archivo [LICENSE](LICENSE)).

- **proyectos/**: los 327 proyectos PlatformIO del libro, uno por carpeta (`NNx-tema`, donde NN es el capítulo). Cada uno lleva `platformio.ini` con un entorno por variante (ESP32, S2, S3, C3, C6 y H2) y una hoja `PRUEBA.md` con el material, las conexiones y lo que debe verse en la placa.
- **soluciones/**: las soluciones con código de los ejercicios.
- **python/**: los programas del PC y los decodificadores de buses.
- **MEDIDAS.md**: las medidas en placa a las que remite el libro con «medida: ver el repositorio», con su estado.
- **INDEX.md**: la lista de proyectos por tomo.

## Empezar
1. Instala VS Code y PlatformIO (capítulo 2 del Tomo 1).
2. Abre la carpeta de un proyecto y elige el entorno de tu placa.
3. Si el proyecto usa WiFi, copia `include/secretos.ejemplo.h` a `include/secretos.h` y pon tus datos. `secretos.h` no se sube nunca.

Todos los programas se han compilado con PlatformIO (núcleo Arduino-ESP32 3.3.13). Las erratas y los cambios por versiones nuevas del núcleo o de las bibliotecas se publican aquí.
