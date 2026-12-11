"""Arranca un Mosquitto privado en puertos libres (pruebas y banco).

Escribe un mosquitto.conf en una carpeta temporal, crea los usuarios
con mosquitto_passwd si se piden y espera a que el puerto acepte
conexiones. Se usa como gestor de contexto:

    with BrokerLocal() as b:
        cliente.connect("127.0.0.1", b.puerto)
"""
from __future__ import annotations

import shutil
import socket
import subprocess
import tempfile
import time
from pathlib import Path

MOSQUITTO = shutil.which("mosquitto") or "/usr/sbin/mosquitto"
PASSWD = shutil.which("mosquitto_passwd") or "/usr/bin/mosquitto_passwd"


def disponible() -> bool:
    return Path(MOSQUITTO).is_file()


def puerto_libre() -> int:
    """Pide al sistema un puerto TCP libre en 127.0.0.1."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def esperar_puerto(puerto: int, segundos: float = 5.0) -> None:
    fin = time.monotonic() + segundos
    while time.monotonic() < fin:
        try:
            with socket.create_connection(("127.0.0.1", puerto), 0.2):
                return
        except OSError:
            time.sleep(0.05)
    raise TimeoutError(f"Mosquitto no abre el puerto {puerto}")


class BrokerLocal:
    """Mosquitto en 127.0.0.1 con la configuración que se le pida.

    usuarios: {"nombre": "clave"} → password_file y sin anónimos.
    acl: texto del archivo de ACL (requiere usuarios).
    websockets: abre además un listener WebSocket.
    tls: {"ca":…, "cert":…, "key":…, "pedir_cert": bool}.
    extra: líneas de configuración añadidas al final.
    """

    def __init__(self, usuarios: dict | None = None,
                 acl: str | None = None, websockets: bool = False,
                 tls: dict | None = None, extra: str = ""):
        self.usuarios, self.acl, self.ws = usuarios, acl, websockets
        self.tls, self.extra = tls, extra
        self.puerto = puerto_libre()
        self.puerto_ws = puerto_libre() if websockets else None
        self.puerto_tls = puerto_libre() if tls else None
        self._proc = None
        self._dir = None

    def configuracion(self) -> str:
        d = Path(self._dir.name)
        lineas = ["per_listener_settings false",
                  f"listener {self.puerto} 127.0.0.1"]
        if self.ws:
            lineas += [f"listener {self.puerto_ws} 127.0.0.1",
                       "protocol websockets"]
        if self.tls:
            lineas += [f"listener {self.puerto_tls} 127.0.0.1",
                       f"cafile {self.tls['ca']}",
                       f"certfile {self.tls['cert']}",
                       f"keyfile {self.tls['key']}"]
            if self.tls.get("pedir_cert"):
                lineas += ["require_certificate true",
                           "use_identity_as_username true"]
        if self.usuarios:
            lineas += ["allow_anonymous false",
                       f"password_file {d / 'passwd'}"]
        else:
            lineas.append("allow_anonymous true")
        if self.acl:
            lineas.append(f"acl_file {d / 'acl'}")
        return "\n".join(lineas) + "\n" + self.extra + "\n"

    def __enter__(self) -> "BrokerLocal":
        if not disponible():
            raise FileNotFoundError(MOSQUITTO)
        self._dir = tempfile.TemporaryDirectory(prefix="mosq-")
        d = Path(self._dir.name)
        if self.usuarios:
            passwd = d / "passwd"
            passwd.touch()
            for nombre, clave in self.usuarios.items():
                subprocess.run([PASSWD, "-b", str(passwd), nombre,
                                clave], check=True,
                               capture_output=True)
            passwd.chmod(0o600)
        if self.acl:
            (d / "acl").write_text(self.acl, encoding="utf-8")
        conf = d / "mosquitto.conf"
        conf.write_text(self.configuracion(), encoding="utf-8")
        self.log = d / "mosquitto.log"
        self._proc = subprocess.Popen(
            [MOSQUITTO, "-c", str(conf), "-v"],
            stdout=open(self.log, "w"), stderr=subprocess.STDOUT)
        try:
            for p in (self.puerto, self.puerto_ws, self.puerto_tls):
                if p:
                    esperar_puerto(p)
        except TimeoutError:
            self.__exit__(None, None, None)
            raise
        return self

    def version(self) -> str:
        r = subprocess.run([MOSQUITTO, "-h"], capture_output=True,
                           text=True)
        return (r.stdout + r.stderr).split("\n", 1)[0].strip()

    def __exit__(self, *exc) -> None:
        if self._proc:
            self._proc.terminate()
            try:
                self._proc.wait(3)
            except subprocess.TimeoutExpired:
                self._proc.kill()
            self._proc = None
        if self._dir:
            self._dir.cleanup()
            self._dir = None
