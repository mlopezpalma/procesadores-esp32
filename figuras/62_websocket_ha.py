"""Figura 62-websocket-ha: la conversación por la API WebSocket de
Home Assistant que hace python/ha/ws.py, con los nombres de los
mensajes de la documentación (developers.home-assistant.io).
"""
import matplotlib.pyplot as plt

from _mensajes import carriles, flecha, guardar, limpiar, nota

fig, ax = plt.subplots(figsize=(4.7, 3.6))
xc, xh = 0.6, 3.6
pasos = [
    (xh, xc, '{"type": "auth_required", "ha_version": …}', False),
    (xc, xh, '{"type": "auth", "access_token": "…"}', False),
    (xh, xc, '{"type": "auth_ok"}', False),
    (xc, xh, '{"id": 1, "type": "subscribe_events", …}', False),
    (xh, xc, '{"id": 1, "type": "result", "success": true}', False),
    (xc, xh, '{"id": 2, "type": "call_service", "domain": "switch", …}',
     False),
    (xh, xc, '{"id": 1, "type": "event", "event": {state_changed}}', True),
    (xh, xc, '{"id": 2, "type": "result", "success": true}', False),
    (xc, xh, '{"id": 3, "type": "ping"}', False),
    (xh, xc, '{"id": 3, "type": "pong"}', False),
]
y0 = len(pasos) * 0.5 + 0.2
carriles(ax, ["Cliente (Python)", "Home Assistant"], [xc, xh], y0, 0)
for i, (a, b, t, disc) in enumerate(pasos):
    flecha(ax, a, b, y0 - 0.45 - i * 0.5, t, discontinua=disc)
nota(ax, 0.62, y0 - 0.3, "autenticación", ha="right")
ax.plot([0.1, 4.1], [y0 - 1.65, y0 - 1.65], color="0.7", lw=0.5, ls=":")
nota(ax, 0.62, y0 - 1.85, "órdenes con id", ha="right")
nota(ax, 2.1, -0.2, "el evento lleva el id de la suscripción", ha="center")
ax.set_xlim(-0.6, 4.3)
ax.set_ylim(-0.4, y0 + 0.5)
limpiar(ax)
guardar(fig, "62-websocket-ha.png")
