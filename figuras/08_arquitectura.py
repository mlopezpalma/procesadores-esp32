"""Figura 8.1 — Arquitectura de dos núcleos del ESP32 y el ESP32-S3 vista por FreeRTOS.

Dos CPU iguales (PRO_CPU = núcleo 0, APP_CPU = núcleo 1) comparten la SRAM interna, los periféricos y la flash/PSRAM
a través de la caché. En cada núcleo se anotan las tareas del sistema según el sdkconfig del núcleo Arduino-ESP32
3.3.13 (CONFIG_ESP_WIFI_TASK_PINNED_TO_CORE_0, CONFIG_LWIP_TCPIP_TASK_AFFINITY = 0, CONFIG_ARDUINO_RUNNING_CORE = 1,
CONFIG_ARDUINO_EVENT_RUNNING_CORE = 1, CONFIG_ESP_TIMER_TASK_AFFINITY = 0). No se dibujan tamaños de caché.
Salida: png/08-arquitectura.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
W, H = 4.7, 3.5
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.axis("off")


def caja(x, y, w, h, texto, relleno="white", negrita=False, estilo="-", tam=7.5):
    ax.add_patch(Rectangle((x, y), w, h, facecolor=relleno, edgecolor="black", lw=0.8, ls=estilo))
    ax.text(x + w / 2, y + h / 2, texto, ha="center", va="center", fontsize=tam,
            fontweight="bold" if negrita else "normal", linespacing=1.2)


def flecha(x0, y0, x1, y1):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="<|-|>", mutation_scale=7, lw=0.8,
                                 color="black", shrinkA=0, shrinkB=0))


# núcleos con sus tareas del sistema
for x, titulo, tareas in ((0.1, "Núcleo 0 (PRO_CPU)", "WiFi · lwIP (tcpip)\nBluetooth · esp_timer\nIPC0 · IDLE0"),
                          (2.45, "Núcleo 1 (APP_CPU)", "loopTask: setup() y loop()\neventos de Arduino\nIPC1 · IDLE1")):
    caja(x, 1.95, 2.15, 1.05, "", relleno="0.92")
    ax.text(x + 1.075, 2.83, titulo, ha="center", va="center", fontweight="bold")
    caja(x + 0.1, 2.05, 1.95, 0.62, tareas, tam=7)
    flecha(x + 1.075, 1.95, x + 1.075, 1.62)
# planificador común, por encima de los dos núcleos
caja(0.1, 3.12, 4.5, 0.28, "Planificador SMP de FreeRTOS: una lista de tareas listas, afinidad por tarea", relleno="0.8", tam=7)
for x in (1.175, 3.525):
    flecha(x, 3.12, x, 3.0)
# bus y memorias
caja(0.1, 1.2, 4.5, 0.42, "Bus interno: los dos núcleos y el DMA ven la misma memoria\n(árbitro: si piden el mismo banco a la vez, uno espera)", tam=7)
caja(0.1, 0.2, 1.4, 0.7, "SRAM interna\nvariables, pilas,\ncolas, IRAM", relleno="0.92", tam=7)
caja(1.65, 0.2, 1.4, 0.7, "Caché\n↕\nflash y PSRAM\n(SPI externo)", relleno="white", tam=7)
caja(3.2, 0.2, 1.4, 0.7, "Periféricos\nUART, SPI, I2S,\ntemporizadores…", relleno="0.92", tam=7)
for x in (0.8, 2.35, 3.9):
    flecha(x, 0.9, x, 1.2)
salida = Path(__file__).parent / "png" / "08-arquitectura.png"
fig.savefig(salida, dpi=300)
print(salida)
