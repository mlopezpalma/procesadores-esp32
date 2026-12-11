"""Infrarrojos NEC: generador de señal y decodificador.

El canal "IR" es la salida de un receptor como el TSOP38238, que
quita la portadora de 38 kHz y entrega 0 mientras llega luz
(activo a nivel bajo). Duraciones del ejemplo ir_nec_transceiver
de ESP-IDF 5.5 (µs):
  cabecera    9000 de ráfaga + 4500 de silencio
  bit 0       560 + 560        bit 1     560 + 1690
  repetición  9000 + 2250 + 560 de ráfaga final
Se envía primero el bit menos significativo: dirección, ~dirección,
orden y ~orden. En el NEC extendido, los 16 primeros bits son una
dirección de 16 bits sin inverso.

Errores que señala el decodificador:
  - duración fuera de tolerancia (ráfaga o silencio);
  - inverso que no cuadra (dirección u orden);
  - trama incompleta (menos de 32 bits antes del silencio final).
"""
from __future__ import annotations

from .base import Decodificador, Evento, Traza
from .senal import Cronograma

CABECERA = (9000e-6, 4500e-6)
REPETICION = (9000e-6, 2250e-6)
RAFAGA = 560e-6
SILENCIO_0 = 560e-6
SILENCIO_1 = 1690e-6
PORTADORA = 38e3


def bits_nec(direccion: int, orden: int, *,
             extendida: bool = False) -> list[int]:
    """Los 32 bits de una trama, en el orden en que se envían."""
    if extendida:
        palabras = [direccion & 0xFF, (direccion >> 8) & 0xFF]
    else:
        palabras = [direccion & 0xFF, ~direccion & 0xFF]
    palabras += [orden & 0xFF, ~orden & 0xFF]
    return [(p >> k) & 1 for p in palabras for k in range(8)]


def senal_nec(tramas: list[tuple[int, int]], fs: float, *,
              repeticiones: int = 0, extendida: bool = False,
              escala: float = 1.0, portadora: bool = False,
              invertida: bool = True, bits_mal: dict | None = None,
              cortar_tras_bits: int | None = None,
              canal: str = "IR") -> Traza:
    """Traza de una o varias órdenes NEC.

    repeticiones:     códigos de repetición tras la última trama
                      (uno cada 110 ms desde el inicio de la anterior).
    escala:           multiplica todas las duraciones (1,05 = 5 %
                      más lento, como un mando con el reloj desviado).
    portadora:        True modula las ráfagas a 38 kHz (la señal del
                      LED, antes del receptor); necesita fs >= 1 MHz.
    invertida:        True = salida del receptor (ráfaga a 0).
    bits_mal:         {índice: nivel} fuerza bits (prueba de errores).
    cortar_tras_bits: la trama se interrumpe tras ese número de bits.
    """
    activo, reposo = (0, 1) if invertida else (1, 0)
    cr = Cronograma({canal: reposo})

    def rafaga(d: float) -> None:
        d *= escala
        if not portadora:
            cr.pon(canal, activo)
            cr.espera(d)
            cr.pon(canal, reposo)
            return
        periodo = 1 / PORTADORA            # 1/3 encendido, 2/3 apagado
        t = 0.0
        while t + periodo <= d + 1e-12:
            cr.pon(canal, activo)
            cr.espera(periodo / 3)
            cr.pon(canal, reposo)
            cr.espera(2 * periodo / 3)
            t += periodo

    def silencio(d: float) -> None:
        cr.espera(d * escala)

    silencio(5e-3)
    for direccion, orden in tramas:
        inicio = cr.t
        bits = bits_nec(direccion, orden, extendida=extendida)
        for k, v in (bits_mal or {}).items():
            bits[k] = v
        rafaga(CABECERA[0])
        silencio(CABECERA[1])
        for k, b in enumerate(bits):
            if cortar_tras_bits is not None and k == cortar_tras_bits:
                break
            rafaga(RAFAGA)
            silencio(SILENCIO_1 if b else SILENCIO_0)
        rafaga(RAFAGA)                    # ráfaga final
        cr.espera(max(0.0, inicio + 0.110 * escala - cr.t))
    for _ in range(repeticiones):
        inicio = cr.t
        rafaga(REPETICION[0])
        silencio(REPETICION[1])
        rafaga(RAFAGA)
        cr.espera(max(0.0, inicio + 0.110 * escala - cr.t))
    cr.espera(5e-3)
    return cr.traza(fs)


class DecodificadorNEC(Decodificador):
    """NEC desde la salida demodulada (o con portadora si se pide).

    tolerancia: fracción admitida en cada duración (0,25 = ±25 %).
    portadora:  True si la traza aún lleva los 38 kHz: las ráfagas
                se rellenan antes de medir, como hace el receptor.
    extendida:  True admite direcciones de 16 bits sin inverso.
    """

    nombre = "nec"

    def __init__(self, *, tolerancia: float = 0.25,
                 portadora: bool = False, extendida: bool = False,
                 invertida: bool = True, canal: str = "IR") -> None:
        self.tolerancia = tolerancia
        self.portadora = portadora
        self.extendida = extendida
        self.invertida = invertida
        self.canal = canal
        self.canales = (canal,)

    def _pulsos(self, traza: Traza) -> list[tuple[int, int, int]]:
        """Tramos (nivel activo 1/0, inicio, fin) en muestras."""
        s = traza.canales[self.canal]
        if self.invertida:
            s = [1 - v for v in s]
        tramos: list[list[int]] = []
        ini = 0
        for i in range(1, len(s) + 1):
            if i == len(s) or s[i] != s[ini]:
                tramos.append([s[ini], ini, i])
                ini = i
        if self.portadora:
            # huecos a 0 de menos de 3 periodos de portadora: dentro
            # de la ráfaga (el receptor integra la luz)
            hueco = 3 * traza.fs / PORTADORA
            juntos: list[list[int]] = []
            for t in tramos:
                if juntos and t[0] == 0 and t[2] - t[1] < hueco \
                        and t[2] < len(s):
                    juntos[-1][2] = t[2]
                    continue
                if juntos and juntos[-1][0] == t[0]:
                    juntos[-1][2] = t[2]
                else:
                    juntos.append(t)
            tramos = juntos
        return [tuple(t) for t in tramos]

    def _cerca(self, d: float, esperado: float) -> bool:
        return abs(d - esperado) <= self.tolerancia * esperado

    def decodificar(self, traza: Traza) -> list[Evento]:
        self.comprobar_canales(traza)
        fs = traza.fs
        tr = self._pulsos(traza)
        ev: list[Evento] = []
        i = 0
        while i < len(tr):
            nivel, a, b = tr[i]
            if nivel != 1 or i + 1 >= len(tr):
                i += 1
                continue
            alto = (b - a) / fs
            bajo = (tr[i + 1][2] - tr[i + 1][1]) / fs
            if self._cerca(alto, CABECERA[0]) and \
                    self._cerca(bajo, REPETICION[1]):
                fin = tr[i + 2][2] if i + 2 < len(tr) else b
                ev.append(Evento(a / fs, fin / fs, "repeticion"))
                i += 3
                continue
            if not (self._cerca(alto, CABECERA[0])
                    and self._cerca(bajo, CABECERA[1])):
                if alto > 2e-3:              # ráfaga larga y rara
                    ev.append(Evento(a / fs, b / fs, "cabecera",
                                     error="cabecera fuera de "
                                     "tolerancia"))
                i += 1
                continue
            i = self._trama(tr, i, fs, ev)
        return ev

    def _trama(self, tr, i, fs, ev) -> int:
        """Lee los 32 bits que siguen a la cabecera en tr[i]."""
        inicio = tr[i][1] / fs
        bits: list[int] = []
        j = i + 2
        while len(bits) < 32 and j + 1 < len(tr):
            _, a, b = tr[j]
            alto = (b - a) / fs
            bajo = (tr[j + 1][2] - tr[j + 1][1]) / fs
            if not self._cerca(alto, RAFAGA):
                texto = f"ráfaga de {alto * 1e6:.0f} µs"
                ev.append(Evento(a / fs, b / fs, "bit", error=texto))
                return j + 1
            if self._cerca(bajo, SILENCIO_1):
                bits.append(1)
            elif self._cerca(bajo, SILENCIO_0):
                bits.append(0)
            else:
                break                         # silencio largo: se acabó
            j += 2
        fin = tr[min(j, len(tr) - 1)][2] / fs
        if len(bits) < 32:
            ev.append(Evento(inicio, fin, "trama",
                             error=f"trama incompleta ({len(bits)} "
                             "de 32 bits)"))
            return j + 1
        bytes_ = [sum(bits[8 * n + k] << k for k in range(8))
                  for n in range(4)]
        d, nd, o, no = bytes_
        error = None
        if o ^ no != 0xFF:
            error = "el inverso de la orden no cuadra"
        if d ^ nd == 0xFF:
            direccion = d
        elif self.extendida:
            direccion = d | (nd << 8)
        else:
            direccion = d
            error = error or "el inverso de la dirección no cuadra"
        ancho = 8 if d ^ nd == 0xFF or not self.extendida else 16
        ev.append(Evento(inicio, fin, "direccion", direccion,
                         extra={"bits": ancho}))
        ev.append(Evento(inicio, fin, "orden", o, error,
                         extra={"direccion": direccion}))
        return j + 1
