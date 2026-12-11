"""WS2812 (NeoPixel): generador de señal y decodificador.

Cada bit es un pulso alto seguido de uno bajo; lo que distingue el 0
del 1 es la anchura del pulso alto. Tiempos de la hoja de datos del
WS2812B (Worldsemi), con ±150 ns en cada uno:
  T0H 0,40 µs   T0L 0,85 µs   T1H 0,80 µs   T1L 0,45 µs
  TH + TL = 1,25 µs ± 600 ns; reinicio (RES): nivel bajo > 50 µs.
Cada LED recibe 24 bits en el orden G, R, B, con el bit más
significativo primero, y pasa el resto a la cadena.

Errores que señala el decodificador:
  - pulso alto fuera de las dos ventanas (ni 0 ni 1 seguro);
  - periodo del bit fuera de 1,25 µs ± 600 ns;
  - número de bits que no es múltiplo de 24 antes del reinicio.
"""
from __future__ import annotations

from bisect import bisect_right

from .base import Decodificador, Evento, Traza
from .senal import Cronograma

T0H, T0L, T1H, T1L = 0.40e-6, 0.85e-6, 0.80e-6, 0.45e-6
TOL = 150e-9                 # tolerancia de cada tiempo
PERIODO, TOL_PERIODO = 1.25e-6, 600e-9
RES = 50e-6                  # nivel bajo mínimo de reinicio


def bits_ws2812(colores: list[tuple[int, int, int]]) -> list[int]:
    """Bits de una cadena de LED (r, g, b): G, R, B y MSB primero."""
    bits = []
    for r, g, b in colores:
        for byte in (g, r, b):
            bits += [(byte >> k) & 1 for k in range(7, -1, -1)]
    return bits


def senal_ws2812(colores: list[tuple[int, int, int]], fs: float, *,
                 t0h: float = T0H, t0l: float = T0L,
                 t1h: float = T1H, t1l: float = T1L,
                 reinicio: float = 70e-6, imagenes: int = 1,
                 hueco_en_bit: int | None = None,
                 hueco: float = 0.0, canal: str = "DIN") -> Traza:
    """Traza de la línea DIN con una o varias imágenes.

    t0h…t1l:      tiempos que genera el emisor (para probar márgenes).
    reinicio:     nivel bajo entre imágenes.
    hueco_en_bit: tras ese bit, el emisor se para `hueco` segundos
                  (una interrupción que retrasa al emisor).
    """
    cr = Cronograma({canal: 0})
    bits = bits_ws2812(colores)
    cr.espera(reinicio)
    for _ in range(imagenes):
        for k, b in enumerate(bits):
            cr.pon(canal, 1)
            cr.espera(t1h if b else t0h)
            cr.pon(canal, 0)
            cr.espera(t1l if b else t0l)
            if hueco_en_bit is not None and k == hueco_en_bit:
                cr.espera(hueco)
        cr.espera(reinicio)
    return cr.traza(fs)


class DecodificadorWS2812(Decodificador):
    """Lee la línea DIN como lo haría el primer LED de la cadena."""

    nombre = "ws2812"

    def __init__(self, canal: str = "DIN") -> None:
        self.canal = canal
        self.canales = (canal,)

    def decodificar(self, traza: Traza) -> list[Evento]:
        self.comprobar_canales(traza)
        s, fs = traza.canales[self.canal], traza.fs
        # flancos de subida y de bajada, en muestras
        sube = [i for i in range(1, len(s)) if s[i - 1] == 0 and s[i]]
        baja = [i for i in range(1, len(s))
                if s[i - 1] == 1 and not s[i]]
        ev: list[Evento] = []
        bits: list[tuple[int, float, float]] = []   # (bit, ini, fin)
        for k, a in enumerate(sube):
            j = bisect_right(baja, a)
            if j == len(baja):
                break
            b = baja[j]
            alto = (b - a) / fs
            siguiente = sube[k + 1] if k + 1 < len(sube) else len(s)
            periodo = (siguiente - a) / fs
            if abs(alto - T0H) <= TOL:
                bit = 0
            elif abs(alto - T1H) <= TOL:
                bit = 1
            else:
                ev.append(Evento(a / fs, b / fs, "bit",
                                 error=f"pulso alto de {alto * 1e9:.0f}"
                                 " ns: ni 0 ni 1"))
                bit = 1 if alto > (T0H + T1H) / 2 else 0
            if (siguiente - b) / fs >= RES:
                # el bajo que sigue es un reinicio: fin de la imagen
                bits.append((bit, a / fs, b / fs))
                self._cerrar(bits, ev, b / fs)
                bits = []
                continue
            if abs(periodo - PERIODO) > TOL_PERIODO:
                ev.append(Evento(a / fs, siguiente / fs, "bit",
                                 error=f"periodo de {periodo * 1e6:.2f}"
                                 " µs fuera de 1,25 ± 0,6"))
            bits.append((bit, a / fs, b / fs))
        if bits:
            self._cerrar(bits, ev, bits[-1][2])
        return sorted(ev, key=lambda e: e.inicio)

    @staticmethod
    def _cerrar(bits, ev, fin) -> None:
        """Agrupa los bits de una imagen en bytes G, R, B."""
        nombres = "GRB"
        n_bytes = len(bits) // 8
        for n in range(n_bytes):
            grupo = bits[8 * n:8 * n + 8]
            valor = sum(b << (7 - k)
                        for k, (b, _, _) in enumerate(grupo))
            ev.append(Evento(grupo[0][1], grupo[-1][2], "dato", valor,
                             extra={"led": n // 3,
                                    "color": nombres[n % 3]}))
        if len(bits) % 24:
            ev.append(Evento(bits[0][1], fin, "reset",
                             error=f"{len(bits)} bits: no es múltiplo "
                             "de 24"))
        else:
            ev.append(Evento(fin, fin, "reset",
                             extra={"leds": len(bits) // 24}))
