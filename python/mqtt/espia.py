"""Espía MQTT: proxy TCP que decodifica el tráfico en los dos sentidos.

Pon el espía entre el cliente (un ESP32 o un programa) y el broker:
el cliente se conecta al puerto del espía y el espía reenvía cada
byte al broker real. Por el camino separa los paquetes y los anota.

    python -m mqtt.espia --escucha 1884 --broker 127.0.0.1:1883

Sirve con MQTT sin cifrar; con TLS solo verías bytes cifrados.
"""
from __future__ import annotations

import argparse
import socket
import threading
import time

from .paquetes import describir, trocear


class Espia:
    """Proxy de un solo cliente. registro: lista de (t, sentido, p)."""

    def __init__(self, broker: tuple[str, int], puerto: int = 0,
                 imprimir: bool = False):
        self.broker, self.imprimir = broker, imprimir
        self.registro: list[tuple[float, str, dict]] = []
        self._srv = socket.create_server(("127.0.0.1", puerto))
        self.puerto = self._srv.getsockname()[1]
        self._version = 4
        self._t0 = time.monotonic()
        self._hilo = threading.Thread(target=self._aceptar, daemon=True)
        self._hilo.start()

    def _aceptar(self) -> None:
        try:
            cli, _ = self._srv.accept()
        except OSError:
            return
        srv = socket.create_connection(self.broker)
        for a, b, sentido in ((cli, srv, "C→B"), (srv, cli, "B→C")):
            threading.Thread(target=self._copiar, args=(a, b, sentido),
                             daemon=True).start()

    def _copiar(self, origen, destino, sentido: str) -> None:
        pendiente = b""
        while True:
            try:
                datos = origen.recv(4096)
            except OSError:
                datos = b""
            if not datos:
                for s in (origen, destino):
                    try:
                        s.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass
                return
            destino.sendall(datos)
            pendiente += datos
            paquetes, pendiente = trocear(pendiente, self._version)
            for p in paquetes:
                self._version = p["version"]
                t = time.monotonic() - self._t0
                self.registro.append((t, sentido, p))
                if self.imprimir:
                    print(f"{t * 1000:9.1f} ms {sentido} "
                          f"{p['tamano']:4d} B  {describir(p)}")

    def tipos(self) -> list[str]:
        """Secuencia «C→B PUBLISH», «B→C PUBACK»…, para las pruebas."""
        return [f"{s} {p['tipo']}" for _, s, p in self.registro]

    def cerrar(self) -> None:
        self._srv.close()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--escucha", type=int, default=1884)
    ap.add_argument("--broker", default="127.0.0.1:1883")
    a = ap.parse_args()
    host, puerto = a.broker.rsplit(":", 1)
    while True:          # un cliente tras otro
        e = Espia((host, int(puerto)), a.escucha, imprimir=True)
        print(f"Esperando cliente en el puerto {e.puerto}…")
        e._hilo.join()
        while True:
            time.sleep(0.5)
            if not any(t.is_alive() for t in threading.enumerate()
                       if t.name != "MainThread"):
                break
        e.cerrar()


if __name__ == "__main__":
    main()
