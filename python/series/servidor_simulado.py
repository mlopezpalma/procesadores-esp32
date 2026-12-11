"""Un InfluxDB 2 de mentira para las pruebas: acepta el protocolo de
líneas por /api/v2/write y contesta consultas sencillas.

No es InfluxDB. Imita lo que el libro necesita comprobar sin
instalarlo:
  - /api/v2/write: token, org, bucket, precisión, gzip y los códigos
    204, 400 (con la línea mala), 401, 404 y 503 con Retry-After.
    A diferencia de InfluxDB, rechaza el lote entero si una línea
    está mal (así la prueba ve el fallo sin ambigüedad).
  - /api/v2/query: entiende solo «_measurement == "…"» y devuelve
    los puntos de esa medida con los campos en columnas (como tras
    un pivot()), en CSV anotado o plano según el «dialect».
  - /health.
Se le pueden inyectar fallos: servidor.fallos.append(503).

    with ServidorSimulado(token="t") as s:
        requests.post(s.url + "/api/v2/write?...", ...)
"""
from __future__ import annotations

import gzip
import json
import re
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .protocolo_lineas import Punto, analizar_lote

A_NS = {"ns": 1, "us": 10**3, "ms": 10**6, "s": 10**9}


class ServidorSimulado:
    def __init__(self, token="token-de-prueba", org="casa",
                 buckets=("libro",)):
        self.token, self.org = token, org
        self.buckets = set(buckets)
        self.puntos: dict[str, list[Punto]] = {b: [] for b in buckets}
        self.fallos: list[int] = []      # códigos a devolver antes
        self.peticiones: list[dict] = []  # registro para las pruebas
        self._srv = ThreadingHTTPServer(("127.0.0.1", 0), _Manejador)
        self._srv.simulado = self
        self.url = f"http://127.0.0.1:{self._srv.server_address[1]}"

    def __enter__(self):
        threading.Thread(target=self._srv.serve_forever,
                         daemon=True).start()
        return self

    def __exit__(self, *exc):
        self._srv.shutdown()
        self._srv.server_close()


def _json(m, codigo, cuerpo, cab=None):
    datos = json.dumps(cuerpo).encode()
    m.send_response(codigo)
    m.send_header("Content-Type", "application/json")
    for k, v in (cab or {}).items():
        m.send_header(k, v)
    m.send_header("Content-Length", str(len(datos)))
    m.end_headers()
    m.wfile.write(datos)


class _Manejador(BaseHTTPRequestHandler):
    def log_message(self, *a):             # silencio en las pruebas
        pass

    @property
    def s(self) -> ServidorSimulado:
        return self.server.simulado

    def _cuerpo(self) -> bytes:
        datos = self.rfile.read(int(self.headers.get("Content-Length",
                                                     0)))
        if self.headers.get("Content-Encoding") == "gzip":
            datos = gzip.decompress(datos)
        return datos

    def _autorizado(self) -> bool:
        if self.headers.get("Authorization") == f"Token {self.s.token}":
            return True
        _json(self, 401, {"code": "unauthorized",
                          "message": "unauthorized access"})
        return False

    def do_GET(self):
        if urlparse(self.path).path == "/health":
            _json(self, 200, {"status": "pass"})
        else:
            _json(self, 404, {"code": "not found"})

    def do_POST(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        cuerpo = self._cuerpo()
        self.s.peticiones.append({"ruta": u.path, "query": q,
                                  "cabeceras": dict(self.headers),
                                  "bytes": len(cuerpo)})
        if not self._autorizado():
            return
        if self.s.fallos:
            codigo = self.s.fallos.pop(0)
            _json(self, codigo, {"code": "unavailable"},
                  {"Retry-After": "1"} if codigo in (429, 503) else {})
            return
        if u.path == "/api/v2/write":
            self._escribir(q, cuerpo)
        elif u.path == "/api/v2/query":
            self._consultar(q, cuerpo)
        else:
            _json(self, 404, {"code": "not found"})

    def _escribir(self, q, cuerpo):
        b = q.get("bucket")
        if q.get("org") != self.s.org or b not in self.s.buckets:
            _json(self, 404, {"code": "not found",
                              "message": f'bucket "{b}" not found'})
            return
        prec = q.get("precision", "ns")
        if prec not in A_NS:
            _json(self, 400, {"code": "invalid",
                              "message": f"precision {prec}"})
            return
        try:
            puntos = analizar_lote(cuerpo.decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as e:
            _json(self, 400, {"code": "invalid", "message": str(e)})
            return
        for p in puntos:
            if p.marca is None:          # sin marca: la del servidor
                p.marca = int(datetime.now(timezone.utc).timestamp()
                              * 10**9)
            else:
                p.marca *= A_NS[prec]
        self.s.puntos[b] += puntos
        self.send_response(204)
        self.end_headers()

    def _consultar(self, q, cuerpo):
        if self.headers.get("Content-Type", "").startswith(
                "application/json"):
            pet = json.loads(cuerpo)
        else:
            pet = {"query": cuerpo.decode()}
        m = re.search(r'from\(bucket:\s*"([^"]+)"\)', pet["query"])
        med = re.search(r'_measurement\s*==\s*"([^"]+)"', pet["query"])
        if not m or m.group(1) not in self.s.buckets or not med:
            _json(self, 400, {"code": "invalid",
                              "message": "consulta no simulada"})
            return
        anotado = (pet.get("dialect") or {}).get(
            "annotations", ["datatype", "group", "default"]) != []
        csv = _csv(self.s.puntos[m.group(1)], med.group(1), anotado)
        datos = csv.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/csv; charset=utf-8")
        self.send_header("Content-Length", str(len(datos)))
        self.end_headers()
        self.wfile.write(datos)


def _tipo(v) -> str:
    if isinstance(v, bool):
        return "boolean"
    if isinstance(v, int):
        return "long"
    if isinstance(v, str):
        return "string"
    return "double"


def _csv(puntos: list[Punto], medida: str, anotado: bool) -> str:
    """Una tabla por conjunto de claves de etiqueta, como Flux: cada
    una con su cabecera y separadas por una línea en blanco."""
    sel = sorted((p for p in puntos if p.medida == medida),
                 key=lambda p: p.marca)
    grupos: dict[tuple, list[Punto]] = {}
    for p in sel:
        grupos.setdefault(tuple(sorted(p.etiquetas)), []).append(p)
    return "".join(_tabla(g, medida, anotado, n)
                   for n, g in enumerate(grupos.values()))


def _tabla(sel: list[Punto], medida: str, anotado: bool,
           n: int) -> str:
    etiquetas = sorted({k for p in sel for k in p.etiquetas})
    campos = sorted({k for p in sel for k in p.campos})
    tipos = {k: next(_tipo(p.campos[k]) for p in sel if k in p.campos)
             for k in campos}
    cols = ["result", "table", "_time", "_measurement",
            *etiquetas, *campos]
    lineas = []
    if anotado:
        lineas += [
            "#datatype,string,long,dateTime:RFC3339,string," +
            ",".join(["string"] * len(etiquetas) +
                     [tipos[c] for c in campos]),
            "#group,false,false,false,true," +
            ",".join(["true"] * len(etiquetas) +
                     ["false"] * len(campos)),
            "#default,_result," + "," * (len(cols) - 2)]
    lineas.append("," + ",".join(cols))
    for p in sel:
        t = datetime.fromtimestamp(p.marca / 1e9, timezone.utc)
        fila = ["", str(n), t.isoformat().replace("+00:00", "Z"),
                medida]
        fila += [p.etiquetas.get(k, "") for k in etiquetas]
        fila += [str(p.campos.get(k, "")).lower()
                 if isinstance(p.campos.get(k), bool)
                 else str(p.campos.get(k, "")) for k in campos]
        lineas.append("," + ",".join(fila))
    return "\r\n".join(lineas) + "\r\n\r\n"
