"""Figura 70-flujo: lo que llega por el cable cuando la API responde en
flujo. Bytes del cuerpo HTTP «chunked» → Fragmentado → LectorSse →
eventos. Ejemplo construido con el formato documentado en
platform.claude.com/docs/en/build-with-claude/streaming.
"""
import matplotlib.pyplot as plt

from _mensajes import GRIS_CLARO, caja, guardar, limpiar

fig, ax = plt.subplots(figsize=(4.7, 2.0))
mono = dict(family="DejaVu Sans Mono", fontsize=6.3, va="top")
caja(ax, 0.0, 0.95, 1.5, 1.85, "", relleno="white")
ax.text(0.05, 2.72, "1F4\\r\\n   (tamaño)\nevent: content_\nblock_delta\\n\n"
        "data: {\"type\":\n\"content_block_\ndelta\",…\n\"text\":"
        "\"Hola\"}}\n\\n\\n\\r\\n\n5C\\r\\n …\n0\\r\\n\\r\\n", **mono)
ax.text(0.75, 2.95, "cuerpo «chunked»", ha="center", fontsize=7,
        weight="bold")
caja(ax, 1.85, 1.95, 1.05, 0.55, "Fragmentado\nquita tamaños", tam=6.8)
caja(ax, 1.85, 0.95, 1.05, 0.55, "LectorSse\njunta líneas", tam=6.8)
kw = dict(arrowstyle="-|>", lw=0.8, color="black")
ax.annotate("", xy=(1.85, 2.22), xytext=(1.5, 2.22), arrowprops=kw)
ax.annotate("", xy=(2.375, 1.5), xytext=(2.375, 1.95), arrowprops=kw)
ax.annotate("", xy=(3.25, 1.22), xytext=(2.9, 1.22), arrowprops=kw)
caja(ax, 3.25, 0.95, 1.7, 1.85, "", relleno=GRIS_CLARO)
ax.text(4.1, 2.95, "eventos", ha="center", fontsize=7, weight="bold")
ax.text(3.3, 2.72, "message_start\n  usage.input_tokens\n"
        "content_block_start\nping\ncontent_block_delta\n"
        "  delta.text = \"Hola\"\ncontent_block_delta …\n"
        "content_block_stop\nmessage_delta\n  usage.output_tokens\n"
        "message_stop", **mono)
ax.set_xlim(-0.05, 5.0)
ax.set_ylim(0.85, 3.1)
limpiar(ax)
guardar(fig, "71-flujo.png")
