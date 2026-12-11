"""Decodificador UART: de una traza TX (o RX) a bytes y errores.

Hace lo mismo que el receptor de la UART: espera un flanco de
bajada (bit de inicio), comprueba que la línea sigue a 0 en el
centro del bit y lee cada bit en su centro, contando el tiempo
desde ese flanco con los baudios nominales. Por eso un error de
baudios se acumula bit a bit y acaba leyendo el bit equivocado.

Errores que señala:
  - falso bit de inicio (un glitch más corto que medio bit);
  - paridad mala;
  - error de trama: el bit de parada está a 0;
  - ruptura (break): toda la trama a 0;
  - trama incompleta al final de la captura.
"""
from __future__ import annotations

from .base import Decodificador, Evento, Traza, flanco_bajada


class DecodificadorUART(Decodificador):
    """UART asíncrona: bits de datos, paridad y parada."""

    nombre = "uart"

    def __init__(self, baudios: float, *, bits: int = 8,
                 paridad: str | None = None, parada: int = 1,
                 canal: str = "TX", invertida: bool = False) -> None:
        if paridad not in (None, "par", "impar"):
            raise ValueError("paridad: None, 'par' o 'impar'")
        self.baudios = baudios
        self.bits = bits
        self.paridad = paridad
        self.parada = parada
        self.canal = canal
        self.canales = (canal,)
        self.invertida = invertida

    def decodificar(self, traza: Traza) -> list[Evento]:
        self.comprobar_canales(traza)
        s = traza.canales[self.canal]
        if self.invertida:
            s = [1 - v for v in s]
        tb = traza.fs / self.baudios        # muestras por bit
        n_par = 1 if self.paridad else 0
        largo = 1 + self.bits + n_par + self.parada
        eventos: list[Evento] = []
        i = 1
        while True:
            i0 = flanco_bajada(s, i)
            if i0 < 0:
                break

            def muestra(k: float) -> int:
                """Nivel en el centro del bit k (0 = inicio)."""
                j = int(i0 + (k + 0.5) * tb)
                return s[j] if j < len(s) else -1

            ini, fin = traza.t(i0), traza.t(i0 + largo * tb)
            if muestra(0) != 0:             # glitch, no es un inicio
                eventos.append(Evento(ini, traza.t(i0 + tb / 2),
                               "glitch", error="falso bit de inicio"))
                i = int(i0 + tb / 2) + 1
                continue
            niveles = [muestra(k) for k in range(1, largo)]
            if -1 in niveles:
                eventos.append(Evento(ini, traza.duracion, "dato",
                               error="trama incompleta"))
                break
            datos = niveles[:self.bits]
            valor = sum(b << k for k, b in enumerate(datos))
            error = None
            extra: dict = {}
            if self.paridad:
                p = niveles[self.bits]
                esperado = sum(datos) % 2
                if self.paridad == "impar":
                    esperado ^= 1
                extra["paridad"] = p
                if p != esperado:
                    error = "paridad mala"
            paradas = niveles[self.bits + n_par:]
            if 0 in paradas:
                if valor == 0 and not any(niveles):
                    eventos.append(Evento(ini, fin, "ruptura",
                                   error="ruptura (break)"))
                    i = self._esperar_reposo(s, i0)
                    continue
                error = "error de trama (parada a 0)"
            eventos.append(Evento(ini, fin, "dato", valor, error,
                                  extra))
            # se vuelve a buscar el inicio desde el centro de la
            # última parada, como hace el receptor
            i = int(i0 + (largo - 0.5) * tb)
        return eventos

    @staticmethod
    def _esperar_reposo(s: list[int], desde: int) -> int:
        """Tras una ruptura, la línea debe volver a 1."""
        for j in range(desde, len(s)):
            if s[j] == 1:
                return j
        return len(s)
