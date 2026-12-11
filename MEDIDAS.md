---
title: "Medidas en placa"
date: 2026-12-10
---

# Medidas en placa

Lista de las medidas que el libro deja para la placa. Cada fila dice el capítulo, el apartado y lo que hay que medir. Cuando una medida se hace, la fila pasa a «Medida» con el valor, la variante, el montaje y la fecha, y la hoja `PRUEBA.md` del proyecto lo recoge.

Total: 285 medidas pendientes (diciembre de 2026).

| Capítulo | Apartado | Qué se mide | Estado |
|---|---|---|---|
| 1 · Qué es un procesador digital | Consumo | ese valor está pendiente de medir en placa) y que se despierta 1 s cada 10 min para medir y enviar un dato. | Pendiente |
| 1 · Qué es un procesador digital | Qué debe verse y cómo saber si falla | Las medidas del programa `01a` en cada variante están pendientes de medir en placa; | Pendiente |
| 2 · VS Code y PlatformIO | Qué debe verse y cómo saber si falla | Los valores exactos están pendientes de medir en placa. | Pendiente |
| 3 · Por dentro del chip | Qué debe verse y cómo saber si falla | Los ciclos medidos de las dos pruebas están pendientes de medir en placa en cada variante. | Pendiente |
| 4 · GPIO, interrupciones y temporizadores | Cómo medir la latencia sin engañarse | Es un ejemplo de cálculo: la cifra real de tu placa está pendiente de medir en placa. | Pendiente |
| 4 · GPIO, interrupciones y temporizadores | Qué debe verse y cómo saber si falla | Las cifras de cada variante están pendientes de medir en placa. | Pendiente |
| 4 · GPIO, interrupciones y temporizadores | Qué debe verse y cómo saber si falla | Las cifras están pendientes de medir en placa. | Pendiente |
| 5 · PWM, LEDC y MCPWM | LEDC: un contador, un divisor y un comparador | el resultado de cada variante está pendiente de medir en placa. | Pendiente |
| 5 · PWM, LEDC y MCPWM | Qué debe verse y cómo saber si falla | Las cifras exactas están pendientes de medir en placa. | Pendiente |
| 6 · Señales analógicas | Por qué el ADC no es lineal cerca de los extremos | Está pendiente de medir en placa. | Pendiente |
| 6 · Señales analógicas | Qué debe verse y cómo saber si falla | Las cifras de cada chip están pendientes de medir en placa. | Pendiente |
| 6 · Señales analógicas | Qué debe verse y cómo saber si falla | Los valores de la lectura y del cambio están pendientes de medir en placa. | Pendiente |
| 7 · FreeRTOS | Exploración cíclica de entradas y salidas | 07d lee los cuatro pines con `digitalRead()` uno tras otro y escribe las cuatro salidas con `digitalWrite()`, así que entre el primero y el último pasan unos microsegundos (pendiente de medir en placa). | Pendiente |
| 7 · FreeRTOS | Qué debe verse y cómo saber si falla | Las cifras están pendientes de medir en placa. | Pendiente |
| 7 · FreeRTOS | Qué debe verse y cómo saber si falla | las cifras reales, que incluyen el coste de los cambios de contexto y de la impresión, están pendientes de medir en placa. | Pendiente |
| 7 · FreeRTOS | Qué debe verse y cómo saber si falla | las cifras son ilustrativas, y las de tu placa están pendientes de medir en placa: | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Para qué sirve | Cada caso trae una tabla «Resultados medidos en placa» con las predicciones calculadas en `repo/calculos/cap08.py` y las celdas de medida marcadas como «(pendiente de medir en placa)». | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 1. Cálculo repartido: Mandelbrot, criba y FFT | Mandelbrot en bloques — ESP32: T₁ / T₂ / S, S3: T₁ / T₂ / S | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 1. Cálculo repartido: Mandelbrot, criba y FFT | Mandelbrot intercalado — ESP32: T₁ / T₂ / S, S3: T₁ / T₂ / S | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 1. Cálculo repartido: Mandelbrot, criba y FFT | Criba hasta 2·10⁶ — ESP32: T₁ / T₂ / S, S3: T₁ / T₂ / S | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 1. Cálculo repartido: Mandelbrot, criba y FFT | 128 FFT de 1024 — ESP32: T₁ / T₂ / S, S3: T₁ / T₂ / S | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 2. Adquisición a 10 kHz sin *jitter* | Sin red, núcleo 0 — ESP32: σ / peor / tarde, S3: σ / peor / tarde, C3: σ / peor / tarde | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 2. Adquisición a 10 kHz sin *jitter* | Red, núcleo 0 — ESP32: σ / peor / tarde, S3: σ / peor / tarde, C3: σ / peor / tarde | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 2. Adquisición a 10 kHz sin *jitter* | Red, sin afinidad — ESP32: σ / peor / tarde, S3: σ / peor / tarde, C3: σ / peor / tarde | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 2. Adquisición a 10 kHz sin *jitter* | Red, núcleo 1 — ESP32: σ / peor / tarde, S3: σ / peor / tarde | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 3. *Pipeline* productor–consumidor: sensor → filtro → envío | Tiempos de etapa (µs/bloque) — ESP32, S3 | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 3. *Pipeline* productor–consumidor: sensor → filtro → envío | Caudal con 1 núcleo (bloques/s) — ESP32, S3 | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 3. *Pipeline* productor–consumidor: sensor → filtro → envío | Caudal con 2 núcleos (bloques/s) — ESP32, S3 | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 3. *Pipeline* productor–consumidor: sensor → filtro → envío | Aceleración — ESP32, S3 | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 4. Interfaz fluida y fusión de sensores | A: todo en `loop()` — ESP32: fps / peor (µs) / tarde, S3: fps / peor (µs) / tarde | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 4. Interfaz fluida y fusión de sensores | B: 2 tareas, 1 núcleo — ESP32: fps / peor (µs) / tarde, S3: fps / peor (µs) / tarde | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 4. Interfaz fluida y fusión de sensores | C: 2 tareas, 2 núcleos — ESP32: fps / peor (µs) / tarde, S3: fps / peor (µs) / tarde | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 5. Audio: filtro FIR y FFT en núcleos distintos | µs por bloque: captura / FIR / FFT — ESP32, S3 | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 5. Audio: filtro FIR y FFT en núcleos distintos | Factor sobre tiempo real, 1 núcleo — ESP32, S3 | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 5. Audio: filtro FIR y FFT en núcleos distintos | Factor sobre tiempo real, 2 núcleos — ESP32, S3 | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 5. Audio: filtro FIR y FFT en núcleos distintos | Pico detectado — ESP32, S3 | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 6. Inferencia y comunicaciones: una red neuronal en un núcleo y la WiFi en el otro | Sin red, núcleo 1 — S3: inf/s / latencia máx. (µs) / datagramas, ESP32: igual | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 6. Inferencia y comunicaciones: una red neuronal en un núcleo y la WiFi en el otro | Red y NN en el núcleo 0 — S3: inf/s / latencia máx. (µs) / datagramas, ESP32: igual | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 6. Inferencia y comunicaciones: una red neuronal en un núcleo y la WiFi en el otro | Red en 0, NN en 1 — S3: inf/s / latencia máx. (µs) / datagramas, ESP32: igual | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 7. Cámara: captura en un núcleo y compresión en el otro | ms por fotograma: captura / JPEG — S3, ESP32 | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 7. Cámara: captura en un núcleo y compresión en el otro | fps con 1 núcleo — S3, ESP32 | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 7. Cámara: captura en un núcleo y compresión en el otro | fps con 2 núcleos — S3, ESP32 | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 7. Cámara: captura en un núcleo y compresión en el otro | Bytes por fotograma JPEG — S3, ESP32 | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 8. Una condición de carrera provocada a propósito | Sin protección — ESP32 (núcleos 0/1), S3 (núcleos 0/1), C3 (núcleo 0/0) | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 8. Una condición de carrera provocada a propósito | *Spinlock* `portMUX` — ESP32 (núcleos 0/1), S3 (núcleos 0/1), C3 (núcleo 0/0) | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 8. Una condición de carrera provocada a propósito | `std::atomic` — ESP32 (núcleos 0/1), S3 (núcleos 0/1), C3 (núcleo 0/0) | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 8. Una condición de carrera provocada a propósito | *Mutex* — ESP32 (núcleos 0/1), S3 (núcleos 0/1), C3 (núcleo 0/0) | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 9. El mismo programa en uno y en dos núcleos | ESP32 — 1 tarea (ms), 2 tareas (ms), `esp_ipc_call` | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 9. El mismo programa en uno y en dos núcleos | ESP32-S3 — 1 tarea (ms), 2 tareas (ms), `esp_ipc_call` | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 9. El mismo programa en uno y en dos núcleos | ESP32-C3 — 1 tarea (ms) | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 9. El mismo programa en uno y en dos núcleos | ESP32-C6 — 1 tarea (ms) | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 10. Exploración de E/S en un núcleo y comunicaciones en el otro | Sin red, núcleo 1 — ESP32: máx. / *jitter* / desb., S3: máx. / *jitter* / desb. | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 10. Exploración de E/S en un núcleo y comunicaciones en el otro | Red, núcleo 0 (como un núcleo) — ESP32: máx. / *jitter* / desb., S3: máx. / *jitter* / desb. | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 10. Exploración de E/S en un núcleo y comunicaciones en el otro | Red, núcleo 1 — ESP32: máx. / *jitter* / desb., S3: máx. / *jitter* / desb. | Pendiente |
| 8 · Los dos núcleos: repartir el trabajo | Caso 10. Exploración de E/S en un núcleo y comunicaciones en el otro | Servicio con peticiones web — ESP32: máx. / *jitter* / desb., S3: máx. / *jitter* / desb. | Pendiente |
| 9 · Memoria, archivos y bajo consumo | El coprocesador ULP cuenta mientras la CPU duerme | LittleFS: escritura / lectura (KB/s) — ESP32, S3, C3, C6 | Pendiente |
| 9 · Memoria, archivos y bajo consumo | El coprocesador ULP cuenta mientras la CPU duerme | SD por SPI a 20 MHz: escritura / lectura (KB/s) — ESP32, S3, C3, C6 | Pendiente |
| 9 · Memoria, archivos y bajo consumo | El coprocesador ULP cuenta mientras la CPU duerme | PSRAM: `memcpy` PSRAM → PSRAM (MB/s) — ESP32, S3 | Pendiente |
| 9 · Memoria, archivos y bajo consumo | El coprocesador ULP cuenta mientras la CPU duerme | *Light sleep*: exceso sobre 2 s (µs) — ESP32, S3, C3, C6 | Pendiente |
| 9 · Memoria, archivos y bajo consumo | El coprocesador ULP cuenta mientras la CPU duerme | Corriente de la placa despierta (mA) — ESP32, S3, C3, C6 | Pendiente |
| 9 · Memoria, archivos y bajo consumo | El coprocesador ULP cuenta mientras la CPU duerme | Corriente de la placa en *deep sleep* — ESP32, S3, C3, C6 | Pendiente |
| 9 · Memoria, archivos y bajo consumo | El coprocesador ULP cuenta mientras la CPU duerme | Tiempo despierto por ciclo en 09e (ms) — ESP32, S3, C3, C6 | Pendiente |
| 10 · UART y RS-232/RS-485 | 10c: RS-485 semidúplex entre dos placas | el tiempo real que imprime la maestra queda (pendiente de medir en placa), porque incluye lo que tarda el controlador de la UART en pasar los bytes al búfer (10c no usa `onReceive`: `recibir` consulta `available()`) y… | Pendiente |
| 10 · UART y RS-232/RS-485 | Qué debe verse y cómo saber si falla | los tiempos quedan pendientes de medir en placa. | Pendiente |
| 11 · I2C | Modos de velocidad y caudal útil | El proyecto 11c mide el tiempo real de la lectura de 14 bytes a las dos frecuencias para que lo compares con este cálculo: (pendiente de medir en placa). | Pendiente |
| 11 · I2C | 11a. Escáner I2C | El tiempo medido será mayor por la sobrecarga del controlador (pendiente de medir en placa). | Pendiente |
| 11 · I2C | 11c. Dos dispositivos en el mismo bus | La diferencia entre lo medido y lo predicho es la sobrecarga del controlador y de la API (pendiente de medir en placa). | Pendiente |
| 11 · I2C | 11d. Recuperar un bus bloqueado | Por eso, en cualquier variante, el paso 2 puede salir ya recuperado tras el primer intento fallido (pendiente de medir en placa). | Pendiente |
| 11 · I2C | Salida esperada | el tiempo del barrido está pendiente de medir en placa): | Pendiente |
| 11 · I2C | El decodificador del libro | el tiempo del barrido está pendiente de medir en placa): | Pendiente |
| 12 · SPI | 12c: medir el caudal | Si aparecen errores a 40 u 80 MHz, no son un fallo del programa: son la integridad de la señal y el retardo de la matriz GPIO (cuántos salen está pendiente de medir en placa). | Pendiente |
| 12 · SPI | 12c: medir el caudal | Compara tus números con la tabla del modelo (pendiente de medir en placa). | Pendiente |
| 12 · SPI | 12d: memoria con DMA y el driver `spi_master` | lo medido debe ser un poco mayor (pendiente de medir en placa). | Pendiente |
| 12 · SPI | Qué debe verse y cómo saber si falla | En 12c, una tabla de 15 filas cuyos valores medidos están pendientes de medir en placa. | Pendiente |
| 13 · 1-Wire | La capa eléctrica: *pull-up*, cable y alcance | Con pocos sensores la caída será pequeña (pendiente de medir en placa); | Pendiente |
| 13 · 1-Wire | 13c. Alimentación parásita | Su último bit es un 0, cuya ranura termina con D = 10 µs a 1, así que la conmutación llega en torno a los 10 µs que permite la hoja de datos (pendiente de medir en placa con el analizador). | Pendiente |
| 13 · 1-Wire | 13c. Alimentación parásita | Lo esperable es leer 85 °C (el valor de arranque, porque el sensor se reinicia a mitad de la conversión) o un CRC erróneo (pendiente de medir en placa). | Pendiente |
| 13 · 1-Wire | Salida esperada | Las temperaturas, con cuatro decimales y punto decimal, quedan pendientes de medir en placa; | Pendiente |
| 14 · I2S, TDM y PDM | El espectro: una FFT de 512 puntos | El proyecto 14a imprime el cajón con más energía, que con un silbido de 1 kHz debería salir a 1000 Hz con un error de un cajón, ± (valor calculado en el libro) (pendiente de medir en placa). | Pendiente |
| 14 · I2S, TDM y PDM | 14b. Generador de tonos hacia el MAX98357 | si no, el programa no te dice si el límite está en tu oído o en el altavoz, porque eso solo se sabe midiendo (pendiente de medir en placa). | Pendiente |
| 14 · I2S, TDM y PDM | 14c. Micrófono PDM: filtro del periférico o CIC por software | Comprueba con el analizador que CLK sale a 1,024 MHz (pendiente de medir en placa). | Pendiente |
| 14 · I2S, TDM y PDM | 14e. DMA: búferes circulares y latencia medida | Los valores medidos se compararán con la tabla de latencias (pendiente de medir en placa). | Pendiente |
| 14 · I2S, TDM y PDM | Salida esperada | Los valores reales quedan pendientes de medir en placa. | Pendiente |
| 15 · CAN (TWAI) | 15d. Errores provocados y contadores TEC/REC | Los valores concretos de TEC y REC en cada caso quedan pendientes de medir en placa. | Pendiente |
| 16 · RMT: señales a medida | Qué debe verse y cómo saber si falla | el programa trae 8, que es lo que imprimirá si no lo cambias), y los tiempos están pendientes de medir en placa. | Pendiente |
| 16 · RMT: señales a medida | Qué debe verse y cómo saber si falla | En 16c, `10 pulsos altos: media … us, min …, max … (pedido 100 us)`, con los tiempos pendientes de medir en placa. | Pendiente |
| 17 · USB | Transacciones, tramas y tipos de transferencia | lo que consigue de verdad el USB-Serial/JTAG del ESP32 depende del controlador y del programa, y está pendiente de medir en placa. | Pendiente |
| 17 · USB | Qué debe verse y cómo saber si falla | pendiente de medir en placa): | Pendiente |
| 18 · Ethernet y el bus SDIO/SDMMC | Qué debe verse y cómo saber si falla | los tiempos están pendientes de medir en placa. | Pendiente |
| 20 · Sensores ambientales | BME280: presión, temperatura y humedad en un chip | El proyecto 20b lo hace y te deja cambiar de modo para que compares (pendiente de medir en placa). | Pendiente |
| 20 · Sensores ambientales | 20f. Dos luxómetros | No será exactamente 1: las respuestas espectrales de los dos chips no son idénticas, y con luz LED, incandescente o solar la diferencia cambia (pendiente de medir en placa). | Pendiente |
| 20 · Sensores ambientales | 20h. Siete sensores en el mismo bus I2C | Compáralo con lo que ocupa el bus según el capítulo (capítulo citado): casi todo el tiempo es espera de los sensores, no bytes en el bus (pendiente de medir en placa). | Pendiente |
| 20 · Sensores ambientales | Salida esperada | Los valores concretos dependen de tu habitación (pendiente de medir en placa). | Pendiente |
| 21 · Acelerómetros, giróscopos e IMU | El podómetro | Los umbrales del proyecto (0,12 g y −0,05 g) son supuestos de partida: dependen de la persona, del calzado y de dónde lleve el sensor, y hay que ajustarlos midiendo (pendiente de medir en placa). | Pendiente |
| 21 · Acelerómetros, giróscopos e IMU | Diferencias entre variantes | los C3, C6 y H2 (RISC-V) no tienen FPU y emulan la coma flotante por software: el coste por paso del proyecto 21e lo muestra (pendiente de medir en placa). | Pendiente |
| 21 · Acelerómetros, giróscopos e IMU | Salida esperada | tras las seis posiciones, offsets de unas decenas de mg como mucho (la hoja de datos admite ±50 mg en x e y) y escalas cercanas a 1 (pendiente de medir en placa). | Pendiente |
| 21 · Acelerómetros, giróscopos e IMU | Salida esperada | - **21b**: `CAÍDA LIBRE`, `GOLPE` y una altura del orden de la real (pendiente de medir en placa). | Pendiente |
| 22 · Distancia, presencia y radar | El HLK-LD2450: posición de hasta tres personas | el sentido real, compruébalo en placa acercando y alejando la mano (pendiente de medir en placa). | Pendiente |
| 22 · Distancia, presencia y radar | La WiFi como radar: CSI | Lo que no hemos comprobado aún es su funcionamiento en placa: `bibliotecas-fuentes.md` anota que, de CSI, solo se verificó que la API existe (pendiente de medir en placa). | Pendiente |
| 22 · Distancia, presencia y radar | 22f. WiFi CSI como radar de presencia | Lo correcto es medir la fluctuación con la habitación vacía durante unos minutos y poner el umbral unas desviaciones típicas por encima (pendiente de medir en placa). | Pendiente |
| 22 · Distancia, presencia y radar | Salida esperada | Los valores medidos en placa están pendientes (pendiente de medir en placa). | Pendiente |
| 23 · GPS y otros sensores | 23d. Hora UTC con el PPS | La deriva de tu placa: (pendiente de medir en placa). | Pendiente |
| 23 · GPS y otros sensores | 23f. NEO-M8N a 10 Hz con la biblioteca de SparkFun | Corriente con y sin ahorro: (pendiente de medir en placa). | Pendiente |
| 23 · GPS y otros sensores | Salida esperada | El tiempo hasta el primer fijo en frío y en caliente: (pendiente de medir en placa). | Pendiente |
| 24 · Actuadores básicos | La sobretensión al apagar: L·di/dt | El valor real de tu relé está pendiente de medir en placa con un medidor LCR (con la armadura en reposo y atraída sale distinto, porque el entrehierro cambia la inductancia). | Pendiente |
| 24 · Actuadores básicos | El diodo de rueda libre | un relé concreto soltará antes, y su valor está pendiente de medir en placa. | Pendiente |
| 24 · Actuadores básicos | Pérdidas de conmutación | pendiente de medir con el osciloscopio), salen (valor calculado en el libro) a 1 kHz, (valor calculado en el libro) a 5 kHz y (valor calculado en el libro) a 20 kHz. | Pendiente |
| 24 · Actuadores básicos | El WS2812: un LED con un registro de desplazamiento | pendiente de medir en placa con la tira en negro). | Pendiente |
| 24 · Actuadores básicos | El WS2812: un LED con un registro de desplazamiento | pendiente de medir en placa), una tira de 1 m y 60 LED en blanco cae (valor calculado en el libro) al final, y una de 144 LED, (valor calculado en el libro). | Pendiente |
| 24 · Actuadores básicos | Qué debe verse y cómo saber si falla | La corriente real, medida en la fuente, está pendiente de medir en placa: compárala con la estimada. | Pendiente |
| 25 · Motores DC y puente H | Para qué sirve | esas medidas están pendientes de medir en placa. | Pendiente |
| 25 · Motores DC y puente H | Medir tu motor | Las medidas de tu motor están pendientes de medir en placa. | Pendiente |
| 25 · Motores DC y puente H | Tiempo muerto en un puente discreto | aquí eso es justo lo que se quiere, porque el lado bajo es la onda del alto invertida, así que debe quedar a 1 tras el tiempo muerto (pendiente de medir en placa). | Pendiente |
| 25 · Motores DC y puente H | Qué debe verse y cómo saber si falla | la medida está pendiente de medir en placa). | Pendiente |
| 25 · Motores DC y puente H | Qué debe verse y cómo saber si falla | Los valores están pendientes de medir en placa. | Pendiente |
| 26 · Encoders y control PID | Para qué sirve | Lo que mida tu placa va en la hoja de pruebas y, hasta entonces, se escribe «(pendiente de medir en placa)». | Pendiente |
| 26 · Encoders y control PID | Ritmo fijo: el temporizador hardware | El valor medido está pendiente de medir en placa. | Pendiente |
| 26 · Encoders y control PID | Qué debe verse y cómo saber si falla | las métricas medidas están pendientes de medir en placa. | Pendiente |
| 27 · Motores paso a paso y servos | TMC2209: corriente, silencio y diagnóstico por UART | Los números de tu montaje quedan pendientes de medir en placa. | Pendiente |
| 27 · Motores paso a paso y servos | Rampas: por qué el motor no puede arrancar a toda velocidad | la tuya queda pendiente de medir en placa. | Pendiente |
| 27 · Motores paso a paso y servos | Servos serie STS/SCS: un bus semidúplex | el tiempo real lo mide el programa 27e y queda pendiente de medir en placa. | Pendiente |
| 27 · Motores paso a paso y servos | Qué debe verse y cómo saber si falla | El hueco máximo entre llamadas a `run()` lo da el propio programa (pendiente de medir en placa); | Pendiente |
| 27 · Motores paso a paso y servos | Qué debe verse y cómo saber si falla | es el valor teórico, y el real, con la espera de 5 ms del bucle, queda pendiente de medir en placa) o unos 100 ms más con la rampa en S. | Pendiente |
| 28 · Motores sin escobillas (BLDC) | El sensor: el encoder magnético AS5600 | El tiempo real de cada lectura, con el *software* de Arduino incluido, lo mide el programa 28d y queda pendiente de medir en placa. | Pendiente |
| 28 · Motores sin escobillas (BLDC) | El lazo FOC en un núcleo y las comunicaciones en el otro | la comparación entre ESP32 o S3 y C3 o C6 está pendiente de medir en placa. | Pendiente |
| 28 · Motores sin escobillas (BLDC) | Qué debe verse y cómo saber si falla | La frecuencia del lazo queda pendiente de medir en placa en cada variante. | Pendiente |
| 29 · Robótica móvil | Para qué sirve | Lo que mida tu robot va en las hojas de prueba y, hasta entonces, se escribe «(pendiente de medir en placa)». | Pendiente |
| 29 · Robótica móvil | El lazo de cada rueda a 200 Hz | El modelo no incluye la masa del robot, que añade inercia a cada rueda: en el suelo el lazo será algo más lento, y quizá haya que subir ki (pendiente de medir en placa). | Pendiente |
| 29 · Robótica móvil | Qué debe verse y cómo saber si falla | mide con una cinta dónde acaba de verdad y compáralo con la última pose que dice la telemetría (pendiente de medir en placa). | Pendiente |
| 30 · Robot de equilibrio (péndulo invertido) | Para qué sirve | Lo que se mide en placa se escribe «(pendiente de medir en placa)». | Pendiente |
| 30 · Robot de equilibrio (péndulo invertido) | Por qué 500 Hz y por qué en un núcleo | Por el lado del coste, la lectura de los 14 bytes del MPU6050 a 400 kHz tarda unos (valor calculado en el libro) ((valor calculado en el libro) del periodo), y el cálculo, decenas de microsegundos (pendiente de medir … | Pendiente |
| 30 · Robot de equilibrio (péndulo invertido) | Qué debe verse y cómo saber si falla | En la telemetría, θ oscila menos de un grado alrededor de cero (pendiente de medir en placa) y el tiempo de cálculo está muy por debajo de 2000 µs (pendiente de medir en placa). | Pendiente |
| 30 · Robot de equilibrio (péndulo invertido) | Qué debe verse y cómo saber si falla | Súbela a 20: lo esperable es que se vuelva torpe (los dos comportamientos están pendientes de medir en placa). | Pendiente |
| 31 · Brazo robótico | Para qué sirve | Lo que mida tu brazo se escribe «(pendiente de medir en placa)». | Pendiente |
| 31 · Brazo robótico | Qué debe verse y cómo saber si falla | mide con una regla dónde está la punta de verdad (pendiente de medir en placa). | Pendiente |
| 32 · micro-ROS y ROS 2 | Para qué sirve | Todo lo que dependa de eso se escribe «(pendiente de medir en placa)». | Pendiente |
| 32 · micro-ROS y ROS 2 | El nodo puente en Python y sus pruebas | Es una prueba de la lógica del nodo, no de ROS: que los nombres de los campos de los mensajes reales coincidan con los de la prueba se comprueba solo con ROS 2 instalado (pendiente de medir en placa). | Pendiente |
| 32 · micro-ROS y ROS 2 | Qué debe verse y cómo saber si falla | `ros2 node list` muestra `/robot_esp32` y `ros2 topic hz /odom` da unos 20 Hz (pendiente de medir en placa). | Pendiente |
| 33 · Pantallas sencillas | El adaptador I2C: un PCF8574 que mueve los pines | el proyecto 33a mide el tiempo real (pendiente de medir en placa). | Pendiente |
| 33 · Pantallas sencillas | 33b. TM1637 con el protocolo a mano | El cálculo da (valor calculado en el libro) de bus (los semiperiodos de `delayMicroseconds`) más lo que tarden las unas 220 llamadas a `digitalWrite` y las 7 a `digitalRead` de una actualización (pendiente de medir en… | Pendiente |
| 33 · Pantallas sencillas | Salida esperada | En el monitor, líneas como `T = 21.3, línea escrita en … us` (la temperatura es simulada y el tiempo, pendiente de medir en placa). | Pendiente |
| 34 · OLED | I2C a 400 kHz frente a SPI: imágenes por segundo | El proyecto 34d mide las dos cosas juntas (pendiente de medir en placa). | Pendiente |
| 34 · OLED | 34a. U8g2: controlador, búfer, tildes y tiempo de una imagen | con páginas, el mismo bus y más tiempo de CPU (pendiente de medir en placa). | Pendiente |
| 34 · OLED | 34b. Adafruit SSD1306 y GFX | La diferencia es el búfer de 1024 B, más lo que añada el gestor de memoria (pendiente de medir en placa). | Pendiente |
| 35 · TFT en color | Sprites: dibujar fuera de la pantalla | (SRAM de `investigacion/variantes.json`.) Además, `malloc` necesita un **bloque contiguo** de ese tamaño, y la memoria libre suele estar partida en varios trozos, así que aunque sobren 200 KB en total puede no haber 1… | Pendiente |
| 35 · TFT en color | Montaje | mide la corriente antes de conectarlo directamente a un pin (pendiente de medir en placa). | Pendiente |
| 35 · TFT en color | 35a. La configuración y la primera imagen | lo que mida de más es el coste de la biblioteca (pendiente de medir en placa). | Pendiente |
| 35 · TFT en color | 35b. Sprites y doble búfer con DMA | - **Líneas 83–84**: el programa alterna los dos modos cada 5 s e imprime las imágenes por segundo de cada uno, para compararlas con el modelo: (valor calculado en el libro) frente a (valor calculado en el libro) con 2… | Pendiente |
| 35 · TFT en color | 35d. El medidor en dos núcleos | - **Líneas 103–111**: cada 2 s, las imágenes por segundo y las muestras por segundo, que deben estar cerca de 1000 (pendiente de medir en placa). | Pendiente |
| 36 · Pantallas táctiles | Para qué sirve | Lo que mida tu placa va en la hoja de pruebas y, hasta entonces, se escribe «(pendiente de medir en placa)». | Pendiente |
| 36 · Pantallas táctiles | Los buses de pantalla: SPI, i80 y RGB | Las medidas de los proyectos 36b y 36d te dirán cuánto se pierde (pendiente de medir en placa). | Pendiente |
| 36 · Pantallas táctiles | Qué debe verse y cómo saber si falla | Con 36a en el CYD: tras calibrar, el trazo amarillo cae bajo el puntero en toda la pantalla y el monitor muestra los gestos y una línea como `crudo 2051 1987  px 155.2 118.9  Z1  612 Z2 1410  R 219 ohm  IRQ 0` (valore… | Pendiente |
| 36 · Pantallas táctiles | Ejercicios | Mide en tu placa (pendiente de medir en placa) la resistencia de contacto de 36a con un dedo, un puntero y una uña. | Pendiente |
| 37 · LVGL a fondo | Para qué sirve | Los fotogramas por segundo y el uso de CPU los mide el propio programa en la placa: hasta que Manuel los anote, «(pendiente de medir en placa)». | Pendiente |
| 37 · LVGL a fondo | Rendimiento: qué medir y cómo | Los valores en placa: pendiente de medir en placa. | Pendiente |
| 37 · LVGL a fondo | Qué debe verse y cómo saber si falla | Fotogramas y CPU: pendiente de medir en placa. | Pendiente |
| 37 · LVGL a fondo | Ejercicios | Mide en la placa (pendiente de medir en placa) el porcentaje de CPU de LVGL que imprime 37c en la pestaña de la gráfica, con `LV_DEF_REFR_PERIOD` a 20 y a 33 ms. | Pendiente |
| 38 · Tinta electrónica | Para qué sirve | Los tiempos y corrientes de tu montaje: pendiente de medir en placa. | Pendiente |
| 38 · Tinta electrónica | 38a: refresco completo frente a parcial | los tiempos salen por el monitor (pendiente de medir en placa). | Pendiente |
| 38 · Tinta electrónica | Qué debe verse y cómo saber si falla | Con 38a: un refresco completo con varios parpadeos, el número que cambia sin parpadear en los parciales y una línea de tiempos por cambio (pendiente de medir en placa; | Pendiente |
| 38 · Tinta electrónica | Ejercicios | Mide en tu placa (pendiente de medir en placa) los tiempos de 38a con el panel a temperatura ambiente y después de diez minutos en el frigorífico. | Pendiente |
| 39 · WiFi: fundamentos y conexión | El consumo, calculado | La medida en tu placa está **pendiente de medir en placa**, y será peor: la placa de desarrollo añade su regulador, el LED y el conversor USB. | Pendiente |
| 39 · WiFi: fundamentos y conexión | Qué debe verse y cómo saber si falla | los tuyos, pendientes de medir en placa. | Pendiente |
| 40 · WiFi avanzado | Proyecto 40b: iperf3 contra el ESP32 | Las cifras en tu placa están **pendientes de medir en placa**: apúntalas a 1 m, a 5 m y tras una pared, con el RSSI de cada sitio. | Pendiente |
| 40 · WiFi avanzado | Proyecto 40d: medir distancias con FTM | Los resultados de tus placas están **pendientes de medir en placa**. | Pendiente |
| 40 · WiFi avanzado | Proyecto 40g: el WiFi en un núcleo y la aplicación en el otro | ESP32 — Vueltas/s, Peor desvío, Datagramas/s | Pendiente |
| 40 · WiFi avanzado | Proyecto 40g: el WiFi en un núcleo y la aplicación en el otro | ESP32 — Vueltas/s, Peor desvío, Datagramas/s | Pendiente |
| 40 · WiFi avanzado | Proyecto 40g: el WiFi en un núcleo y la aplicación en el otro | S3 — Vueltas/s, Peor desvío, Datagramas/s | Pendiente |
| 40 · WiFi avanzado | Proyecto 40g: el WiFi en un núcleo y la aplicación en el otro | S3 — Vueltas/s, Peor desvío, Datagramas/s | Pendiente |
| 41 · HTTP y la web en el ESP32 | HTTPS: TLS y la cadena de certificados | A eso hay que sumar el cálculo criptográfico de la placa (firmas e intercambio de claves), que el proyecto mide e imprime (pendiente de medir en placa). | Pendiente |
| 41 · HTTP y la web en el ESP32 | Cuántas conexiones aguanta la placa | Mide `ESP.getFreeHeap()` antes, durante y después de una petición HTTPS en tu placa (pendiente de medir en placa) antes de abrir varias a la vez. | Pendiente |
| 41 · HTTP y la web en el ESP32 | Diferencias entre variantes | Su comportamiento en cada placa está pendiente de medir en placa. | Pendiente |
| 41 · HTTP y la web en el ESP32 | Qué debe verse y cómo saber si falla | Los tiempos de cada uno están pendientes de medir en placa. | Pendiente |
| 42 · MQTT: fundamentos y clientes | Diferencias entre variantes | - Una sesión TLS ocupa varias decenas de kilobytes de RAM durante el apretón de manos (pendiente de medir en placa con `ESP.getFreeHeap()` antes y después de conectar). | Pendiente |
| 42 · MQTT: fundamentos y clientes | TLS: que nadie lea ni suplante | El coste importante es el **apretón de manos** inicial, de varias decenas de milisegundos a algunos segundos según la variante y el tipo de clave (pendiente de medir en placa): por eso conviene mantener la conexión y … | Pendiente |
| 42 · MQTT: fundamentos y clientes | 42d. Varias placas coordinadas | ¿Qué precisión tiene el «a la vez»? Cada placa recibe el `tic` con el retraso de su propio camino por WiFi y por el broker, de unos milisegundos con variaciones (pendiente de medir en placa con dos LED y un analizador… | Pendiente |
| 42 · MQTT: fundamentos y clientes | Salida esperada | Los números de temperatura, RSSI y memoria son de ejemplo (pendiente de medir en placa). | Pendiente |
| 43 · MQTT avanzado y en producción | Latencia y caudal según el QoS, medidos | En una placa real se suman el tiempo en el aire, las esperas de la WiFi y la CPU del ESP32 (pendiente de medir en placa con el 43d y el espía). | Pendiente |
| 43 · MQTT avanzado y en producción | Una cola que sobrevive a la red y a los apagones | El tiempo real está pendiente de medir en placa. | Pendiente |
| 43 · MQTT avanzado y en producción | Actualización OTA ordenada por MQTT | Lo real está pendiente de medir en placa. | Pendiente |
| 43 · MQTT avanzado y en producción | Dos núcleos: la red en uno y la adquisición en el otro | Los retrasos máximos de cada caso están pendientes de medir en placa. | Pendiente |
| 43 · MQTT avanzado y en producción | Salida esperada | los tiempos de cada fase están pendientes de medir en placa. | Pendiente |
| 44 · ESP-NOW | Cifrado | Cifrar no cambia el número de tramas, pero sí el tamaño: CCMP añade una cabecera y un código de integridad (pendiente de medir en placa el efecto en el tiempo de ida y vuelta, con el 44b). | Pendiente |
| 44 · ESP-NOW | Tiempo en el aire, latencia y caudal, calculados | En la práctica, el *callback* de envío, la cola de la pila WiFi y tu programa añaden tiempo, y el caudal y la latencia reales están **pendientes de medir en placa** con el proyecto 44b. | Pendiente |
| 44 · ESP-NOW | Alcance: el balance del enlace | El alcance real está **pendiente de medir en placa**, con el RSSI que imprime el 44a a varias distancias. | Pendiente |
| 44 · ESP-NOW | 44d. Sensor con deep sleep | El tiempo activo real hay que medirlo con un amperímetro u osciloscopio (pendiente de medir en placa). | Pendiente |
| 44 · ESP-NOW | Salida esperada | Las salidas de este apartado son ilustrativas: las MAC, el RSSI y los tiempos cambian con cada placa y están pendientes de medir en placa. | Pendiente |
| 44 · ESP-NOW | Salida esperada | 44b en la placa que inicia (los números del RTT son de ejemplo, pendientes de medir en placa): | Pendiente |
| 45 · Bluetooth: fundamentos y ejemplos | Parámetros de conexión, latencia y consumo | El consumo real con Arduino lo pondrás tú: (pendiente de medir en placa). | Pendiente |
| 45 · Bluetooth: fundamentos y ejemplos | Qué debe verse y cómo saber si falla | Los números concretos (intervalo inicial, MTU, el intervalo que acepta el móvil) dependen del central: (pendiente de medir en placa) con un Android y un iPhone. | Pendiente |
| 46 · BLE avanzado | Distancia por RSSI: el modelo log-distancia y su error | Los parámetros A, n y σ de tu casa los obtienes midiendo con 46c y ajustando con `rssi.ajustar()`: (pendiente de medir en placa). | Pendiente |
| 46 · BLE avanzado | BLE 5: 2 Mbit/s, largo alcance y anuncios extendidos | La prueba de alcance real es 46g + 46h: (pendiente de medir en placa). | Pendiente |
| 46 · BLE avanzado | Caudal: MTU, longitud de paquete y PHY | Lo medido con 46j y `python -m ble caudal` siempre saldrá por debajo: (pendiente de medir en placa). | Pendiente |
| 46 · BLE avanzado | Diferencias entre variantes | S3 v2.2 y C6 v1.6, tabla 5-8, y H2 v1.3, tabla 5-6, ciclo del 100 %, corriente de pico): no son comparables entre sí sin mirar la condición de medida, y la del C3 no aparece en su hoja (v2.5), que solo da la del WiFi … | Pendiente |
| 46 · BLE avanzado | 46d: teclado y ratón HID con NimBLE 2.x | Probado en cada sistema: (pendiente de medir en placa). | Pendiente |
| 46 · BLE avanzado | 46k: la pila BLE en el núcleo 0 y la adquisición en el 1 | La magnitud: (pendiente de medir en placa). | Pendiente |
| 46 · BLE avanzado | Qué debe verse y cómo saber si falla | Los valores de MTU, intervalo, PHY y caudal dependen del PC: (pendiente de medir en placa). | Pendiente |
| 47 · Zigbee: fundamentos y dispositivos | El acceso al canal: CSMA-CA y el ACK | Lo real está pendiente de medir en placa. | Pendiente |
| 47 · Zigbee: fundamentos y dispositivos | Alcance | El alcance real está pendiente de medir en placa, con el LQI y el RSSI que muestra el coordinador 48a. | Pendiente |
| 47 · Zigbee: fundamentos y dispositivos | 47f. Enchufe con medida de potencia | El MOSFET IRLZ44N es de nivel lógico, pero 3,3 V en la puerta está en el límite bajo de lo que suele especificar su hoja de datos: comprueba en ella la resistencia RDS(on) a la tensión de puerta más baja que dé y la c… | Pendiente |
| 47 · Zigbee: fundamentos y dispositivos | Salida esperada | (El tiempo despierto es un ejemplo: está pendiente de medir en placa). | Pendiente |
| 48 · Redes Zigbee: coordinador, pasarela e integración | El ampliador y los saltos | Lo real está pendiente de medir en placa. | Pendiente |
| 48 · Redes Zigbee: coordinador, pasarela e integración | Actualizar el firmware por Zigbee (OTA) | El tiempo real, con varios saltos y otros nodos hablando, está pendiente de medir en placa con el 48e. | Pendiente |
| 48 · Redes Zigbee: coordinador, pasarela e integración | Montaje | el conflicto en sí compruébalo en el esquema de tu placa (pendiente de medir en placa). | Pendiente |
| 48 · Redes Zigbee: coordinador, pasarela e integración | Salida esperada | Las salidas de 48a y 48b son ilustrativas: muestran el formato de las líneas, no una medida (direcciones, LQI y RSSI pendientes de medir en placa). | Pendiente |
| 48 · Redes Zigbee: coordinador, pasarela e integración | Salida esperada | 48c en un C6 (los valores de energía son de ejemplo, pendientes de medir en placa): | Pendiente |
| 49 · Thread | Dormir: el nodo dormido y su consumo | Mide tu placa (pendiente de medir en placa) antes de prometer autonomías. | Pendiente |
| 49 · Thread | Thread, Zigbee y WiFi frente a frente | Latencia típica — Thread | Pendiente |
| 49 · Thread | Qué debe verse y cómo saber si falla | Los tiempos que tarda cada nodo en subir a router dependen de los temporizadores de la pila: pendiente de medir en placa. | Pendiente |
| 51 · LoRa y LoRaWAN | 51c. Prueba de alcance con GPS y tarjeta SD | La salida dice cuántas tramas llegaron y cuántas se perdieron, la distancia máxima con recepción y el exponente n de tu terreno (pendiente de medir en placa). | Pendiente |
| 51 · LoRa y LoRaWAN | Qué debe verse y cómo saber si falla | Los nombres salen de la MAC de cada placa, y el RSSI, la SNR y el error de frecuencia son medidas: con las placas a un metro, pendientes de medir en placa. | Pendiente |
| 52 · Meshtastic: redes LoRa en malla | Qué debe verse y cómo saber si falla | Las temperaturas y los tiempos de entrega son pendientes de medir en placa. | Pendiente |
| 53 · Ethernet en la práctica | Ethernet y WiFi a la vez | El tiempo real está pendiente de medir en placa: el proyecto 53c lo publica en cada conmutación. | Pendiente |
| 53 · Ethernet en la práctica | 53b: servidor web y WebSocket por cable | El tiempo de ida y vuelta está pendiente de medir en placa. | Pendiente |
| 53 · Ethernet en la práctica | 53d: caudal con iperf3 | Los resultados están pendientes de medir en placa. | Pendiente |
| 53 · Ethernet en la práctica | Qué debe verse y cómo saber si falla | Las direcciones dependen de tu red y los tiempos están pendientes de medir en placa. | Pendiente |
| 54 · Modbus RTU sobre RS-485 | Qué debe verse y cómo saber si falla | El tiempo de cada ciclo está pendiente de medir en placa; | Pendiente |
| 55 · Modbus TCP y pasarelas industriales | Qué debe verse y cómo saber si falla | Los tiempos de respuesta a través de la pasarela están pendientes de medir en placa; | Pendiente |
| 56 · USB como dispositivo (S2/S3) | CDC: un puerto serie que no tiene baudios | lo que consigas con la placa depende del controlador del PC y de lo rápido que el programa llene el búfer (pendiente de medir en placa). | Pendiente |
| 56 · USB como dispositivo (S2/S3) | 56d: la tarjeta SD como memoria USB | Las tarjetas tardan milisegundos en algunas escrituras y el ESP32 copia cada sector dos veces (pendiente de medir en placa). | Pendiente |
| 57 · Python y el ESP32 | Qué debe verse y cómo saber si falla | Los valores de temperatura y de tiempo son de ejemplo (pendiente de medir en placa). | Pendiente |
| 58 · Aplicaciones de escritorio multiplataforma | Empaquetar | En Windows y en macOS: pendiente de medir. | Pendiente |
| 59 · Páginas web | Qué debe verse y cómo saber si falla | El valor exacto en los extremos está pendiente de medir en placa. | Pendiente |
| 62 · Home Assistant y ESPHome | Qué debe verse y cómo saber si falla | A 25 °C y 50 %, alrededor de (valor calculado en el libro) (pendiente de medir en placa). | Pendiente |
| 63 · Node-RED | Node-RED como pasarela | Estas cuentas no incluyen lo que tarda el medidor en contestar, que hay que medir (pendiente de medir en placa). | Pendiente |
| 64 · Procesado digital de señal: muestreo, FFT y filtros FIR e IIR | ESP-DSP y la aceleración del S3 | Los resultados, para cada variante, son **(pendientes de medir en placa)**; | Pendiente |
| 64 · Procesado digital de señal: muestreo, FFT y filtros FIR e IIR | Salida esperada | Con `b`, unos 0 dB hasta 3000 Hz y −60 dB o menos desde 4000 Hz en el FIR (pendiente de medir en placa; | Pendiente |
| 64 · Procesado digital de señal: muestreo, FFT y filtros FIR e IIR | Salida esperada | - **64b**: tres líneas con los ciclos por muestra y la diferencia máxima (pendiente de medir en placa); | Pendiente |
| 65 · Audio en el ESP32: efectos, ecualizador y análisis | 65a. Cadena de audio con ecualizador de 10 bandas | - **Líneas 42 y 51**: el tiempo de proceso del bloque frente a su duración: la **carga** del núcleo 1, que la interfaz imprime cada 2 s (pendiente de medir en placa; | Pendiente |
| 65 · Audio en el ESP32: efectos, ecualizador y análisis | Salida esperada | - **65a**: `65a: 48000 Hz, bloque 128, DMA 3 x 128` y cada 2 s la carga del audio (unos pocos por ciento, pendiente de medir en placa). | Pendiente |
| 66 · Cámaras en el ESP32 | Proyecto 66a: foto a la microSD | - **Líneas 19–21 y 32.** Mide por separado el tiempo de captura y el de escritura: pendientes de medir en placa. | Pendiente |
| 66 · Cámaras en el ESP32 | Proyecto 66e: cámara de fotos con botón y deep sleep | - **Línea 97.** El tiempo desde el arranque hasta la foto, que es lo que tarda la cámara en «disparar»: pendiente de medir en placa. | Pendiente |
| 66 · Cámaras en el ESP32 | Proyecto 66e: cámara de fotos con botón y deep sleep | Las corrientes reales de tu placa están pendientes de medir en placa. | Pendiente |
| 66 · Cámaras en el ESP32 | Proyecto 66f: captura en un núcleo, compresión y envío en el otro | Los tiempos están pendientes de medir en placa. | Pendiente |
| 67 · Visión artificial clásica en el ESP32 | Cuánto cuesta: operaciones por píxel y tiempo por fotograma | 67a — Medido en placa | Pendiente |
| 67 · Visión artificial clásica en el ESP32 | Cuánto cuesta: operaciones por píxel y tiempo por fotograma | 67b — Medido en placa | Pendiente |
| 67 · Visión artificial clásica en el ESP32 | Cuánto cuesta: operaciones por píxel y tiempo por fotograma | 67c — Medido en placa | Pendiente |
| 67 · Visión artificial clásica en el ESP32 | Cuánto cuesta: operaciones por píxel y tiempo por fotograma | 67d — Medido en placa | Pendiente |
| 67 · Visión artificial clásica en el ESP32 | Cuánto cuesta: operaciones por píxel y tiempo por fotograma | 67e — Medido en placa | Pendiente |
| 68 · Visión con redes neuronales | Lo que cuesta en memoria | por eso el programa reserva 24 KB y pregunta a `arena_used_bytes()` cuánto usó de verdad (pendiente de medir en placa). | Pendiente |
| 68 · Visión con redes neuronales | Lo que cuesta en tiempo | el programa mide el tiempo real (pendiente de medir en placa). | Pendiente |
| 68 · Visión con redes neuronales | Repartir el trabajo: la placa, el PC o la nube | por eso se envía comprimida en JPEG, y el tamaño real depende de la escena (pendiente de medir en placa). | Pendiente |
| 68 · Visión con redes neuronales | Comparativa | YOLOX en el PC (68e) — Tiempo por imagen | Pendiente |
| 68 · Visión con redes neuronales | Comparativa | Medirlo es fácil con lo del capítulo (capítulo citado): la energía por imagen es la potencia media por el tiempo de inferencia, y con la cámara encendida domina la cámara (pendiente de medir en placa). | Pendiente |
| 68 · Visión con redes neuronales | Qué debe verse y cómo saber si falla | Es una salida **ilustrativa**, no copiada de la placa: el tamaño del modelo es el de `modelo_formas.h`, las cuentas de la autoprueba son las que predice Python, el porcentaje de la última línea es un ejemplo, y los ti… | Pendiente |
| 69 · IA dentro del ESP32 (TinyML) con otros sensores | Una red para series temporales: convolución en una dimensión | el programa mide el tiempo real (pendiente de medir en placa). | Pendiente |
| 69 · IA dentro del ESP32 (TinyML) con otros sensores | Qué debe verse y cómo saber si falla | Es una salida **ilustrativa**, no copiada de la placa: las cuentas de la autoprueba son las que predice Python, el gesto y su porcentaje son un ejemplo, y los tiempos y la arena están pendientes de medir en placa. | Pendiente |
| 69 · IA dentro del ESP32 (TinyML) con otros sensores | Ejercicios | Las precisiones son de datos sintéticos y las latencias en placa están pendientes de medir. | Pendiente |
| 70 · Voz: reducción de ruido y reconocimiento | Lo que mide la simulación | El programa 70a mide el tiempo real con `esp_timer` (pendiente de medir en placa). | Pendiente |
| 70 · Voz: reducción de ruido y reconocimiento | ESP-SR en el ESP32-S3 | Son medidas de Espressif en su laboratorio, con su placa y sus micrófonos: con tu montaje, pendiente de medir en placa. | Pendiente |
| 70 · Voz: reducción de ruido y reconocimiento | Reconocimiento en el PC: Whisper en local | En tu PC, pendiente de medir. | Pendiente |
| 70 · Voz: reducción de ruido y reconocimiento | Qué debe verse y cómo saber si falla | Los tiempos de cálculo y de ida y vuelta, pendientes de medir en placa. | Pendiente |
| 71 · El ESP32 y los modelos de lenguaje | La respuesta en flujo: SSE | A cambio, el primer trozo llega mucho antes que la respuesta completa (los tiempos, pendientes de medir en placa). | Pendiente |
| 71 · El ESP32 y los modelos de lenguaje | Imágenes | depende mucho de la escena y está pendiente de medir en placa), que en base64 serían (valor calculado en el libro). | Pendiente |
| 71 · El ESP32 y los modelos de lenguaje | Voz: del micrófono al altavoz | el tiempo, pendiente de medir). | Pendiente |
| 71 · El ESP32 y los modelos de lenguaje | Qué debe verse y cómo saber si falla | Los tiempos y tamaños reales están pendientes de medir en placa. | Pendiente |
| 72 · Generar código con IA | 72e: un ciclo completo, paso a paso (p25) | Los valores reales están pendientes de medir en placa. | Pendiente |
| 73 · Estación meteorológica | El presupuesto de energía | Las hipótesis, todas pendientes de medir en placa: | Pendiente |
| 73 · Estación meteorológica | Dónde se va la carga | Mide la tuya (pendiente de medir en placa) antes de fiarte de la tabla. | Pendiente |
| 73 · Estación meteorológica | Puesta en marcha paso a paso | **El consumo.** Con el amperímetro en serie con la celda (pendiente de medir en placa): dormido debería quedar en decenas de microamperios más el SCD41; | Pendiente |
| 73 · Estación meteorológica | Qué debe verse y cómo saber si falla | los tiempos están pendientes de medir en placa): | Pendiente |
| 74 · Domótica Zigbee | Los requisitos | R2. Latencia — Cómo se comprueba | Pendiente |
| 74 · Domótica Zigbee | El enlace frente a la automatización | pendiente de medir en placa). | Pendiente |
| 74 · Domótica Zigbee | El presupuesto de energía | Las nuevas, todas pendientes de medir: 10 aperturas de la ventana al día y 20 pulsaciones del interruptor. | Pendiente |
| 74 · Domótica Zigbee | Puesta en marcha paso a paso | **Mide.** Los `En la red en … ms` y `Toggle … en … ms` del interruptor (R2), la corriente dormido de los dos aparatos con pila y el tiempo despierto del sensor (pendientes de medir en placa). | Pendiente |
| 75 · Robot autónomo de dos núcleos | Presupuesto de CPU | Las hipótesis de C están en `robot/presupuesto.py` (`TAREAS_75A`) y son **supuestos**: el firmware mide el peor tiempo de cada tarea y lo publica en la telemetría, así que se sustituyen por las medidas cuando las teng… | Pendiente |
| 75 · Robot autónomo de dos núcleos | El seguidor con cámara: geometría y estabilidad | En placa, el error dependerá de cómo la cámara vea la cinta (pendiente de medir en placa). | Pendiente |
| 75 · Robot autónomo de dos núcleos | Puesta en marcha | **Tiempos.** Apunta los peores tiempos de `us` tras diez minutos con WiFi y BLE activos, sustitúyelos en `TAREAS_75A` y vuelve a ejecutar `cap75.py` y las pruebas (pendiente de medir en placa). | Pendiente |
| 76 · Cámara inteligente | Los requisitos, con números | Los números que no se pueden calcular (el tiempo de compresión, el tamaño real de una foto, la distancia a la que detecta) quedan «pendientes de medir en placa» en `PRUEBA.md`. | Pendiente |
| 76 · Cámara inteligente | Decisiones razonadas | Si se le suman unos (valor calculado en el libro) por ciclo para copiar, tapar y reducir (los 6 ms extra son supuestos, pendientes de medir en placa), el núcleo 1 podría analizar (valor calculado en el libro) imágenes… | Pendiente |
| 76 · Cámara inteligente | Decidir: k de n, histéresis y un límite de fotos | El valor real de q depende de tu escena: mídelo dejando la cámara una noche en una sala vacía y contando las imágenes con p ≥ 0,60 en el monitor serie (pendiente de medir en placa). | Pendiente |
| 76 · Cámara inteligente | El tiempo: latencia del aviso | A eso se suma el viaje por la WiFi hasta el broker, unos milisegundos en una red local (pendiente de medir en placa). | Pendiente |
| 76 · Cámara inteligente | Montaje | Déjale aire alrededor y no la metas en una caja cerrada sin probar antes la temperatura (pendiente de medir en placa). | Pendiente |
| 76 · Cámara inteligente | Qué debe verse y cómo saber si falla | El tamaño de cada JPEG está pendiente de medir en placa; | Pendiente |
| 77 · Registrador con IA | Los requisitos, con números | Lo que solo se sabe midiendo (el tiempo despierto real, la corriente media, el alcance en tu taller) queda en `PRUEBA.md` como «pendiente de medir en placa». | Pendiente |
| 77 · Registrador con IA | El presupuesto de energía | - Supuestos (pendientes de medir en placa): 40 ms para arrancar e iniciar el sensor; | Pendiente |
| 78 · Rastreador GPS por LoRa | Energía y autonomía | El tiempo hasta el fijo es la medida más importante que puedes hacer en placa (pendiente de medir en placa). | Pendiente |
| 78 · Rastreador GPS por LoRa | Puesta en marcha | con el INA219 del capítulo (capítulo citado), mide la carga de un despertar (pendiente de medir en placa). | Pendiente |
| 79 · Panel domótico táctil | Para qué sirve | Los fotogramas reales, el uso de CPU y los tiempos de respuesta los mide el propio programa en la placa: «(pendiente de medir en placa)». | Pendiente |
| 79 · Panel domótico táctil | La lógica: un aparato es una pequeña máquina de estados | En una red de casa, con el broker en la misma LAN, eso es cosa de decenas o cientos de milisegundos (pendiente de medir en placa). | Pendiente |
| 79 · Panel domótico táctil | Presupuesto de fotogramas | Las dos hipótesis se sustituyen por la medida: el monitor de rendimiento de LVGL y la línea `LVGL: … % del núcleo 1` del monitor serie (pendiente de medir en placa). | Pendiente |
| 79 · Panel domótico táctil | Presupuesto de memoria | El programa imprime al arrancar la PSRAM y la SRAM libres: anótalas (pendiente de medir en placa). | Pendiente |
| 79 · Panel domótico táctil | 79b: el nodo de relés | Que no haya clic con tu módulo se comprueba en placa (pendiente de medir en placa). | Pendiente |
| 79 · Panel domótico táctil | Qué debe verse y cómo saber si falla | En el monitor serie, la memoria libre al arrancar y el porcentaje de núcleo de LVGL cada segundo (pendientes de medir en placa). | Pendiente |
| 80 · Seguridad | Qué debe verse y cómo saber si falla | Todo pendiente de medir en placa. | Pendiente |
