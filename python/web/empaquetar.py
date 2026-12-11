"""Empaqueta la página de web/placa para el LittleFS del 59c.

Parte de index.html, sigue sus <script src>, <link href> e
«import … from» y copia comprimido con gzip solo lo que la página
usa, con la misma estructura de carpetas:

    web/placa/index.html  →  data/index.html.gz
    web/comun/estilo.css  →  data/comun/estilo.css.gz

En la placa, «../comun/estilo.css» pedido desde /index.html es
/comun/estilo.css: subir de la raíz se queda en la raíz. Por eso los
mismos archivos valen en el PC y en el ESP32 sin tocarlos.

    python -m web.empaquetar            # escribe data/ y resume
    python -m web.empaquetar --comprobar   # falla si data/ está viejo
"""
from __future__ import annotations

import gzip
import posixpath
import re
import sys
from pathlib import Path

WEB = Path(__file__).resolve().parents[2] / "web"
RAIZ = WEB / "placa"
DATA = (WEB.parent / "proyectos" / "59c-pagina-en-la-placa" / "data")
RE_REF = re.compile(r"""(?:src|href)="([^":]+)"|from\s+"([^"]+)\"""")


def referencias(ruta: Path) -> list[Path]:
    """Archivos locales que nombra un HTML, CSS o JS."""
    texto = ruta.read_text(encoding="utf-8")
    refs = [a or b for a, b in RE_REF.findall(texto)]
    return [(ruta.parent / r).resolve() for r in refs]


def necesarios(inicio: Path = RAIZ / "index.html") -> list[Path]:
    """index.html y todo lo que alcanza, sin repetir."""
    vistos, pendientes = [], [inicio.resolve()]
    while pendientes:
        f = pendientes.pop()
        if f in vistos:
            continue
        if not f.is_file():
            raise FileNotFoundError(f"{f} no existe")
        vistos.append(f)
        pendientes += referencias(f)
    return sorted(vistos)


def destino(f: Path) -> str:
    """Ruta en LittleFS: la de RAIZ queda en «/», las demás debajo."""
    rel = posixpath.relpath(f.as_posix(), RAIZ.as_posix())
    while rel.startswith("../"):          # ../comun/x → comun/x
        rel = rel[3:]
    return rel


def comprimir(datos: bytes) -> bytes:
    # mtime=0: el mismo archivo da siempre los mismos bytes
    return gzip.compress(datos, compresslevel=9, mtime=0)


def empaquetar(salida: Path = DATA) -> list[tuple[str, int, int]]:
    filas = []
    for f in necesarios():
        crudo = f.read_bytes()
        gz = comprimir(crudo)
        d = salida / (destino(f) + ".gz")
        d.parent.mkdir(parents=True, exist_ok=True)
        d.write_bytes(gz)
        filas.append((destino(f), len(crudo), len(gz)))
    return filas


def al_dia(salida: Path = DATA) -> list[str]:
    """Diferencias entre data/ y lo que saldría ahora."""
    malos = []
    esperados = set()
    for f in necesarios():
        d = salida / (destino(f) + ".gz")
        esperados.add(d)
        if not d.is_file() or d.read_bytes() != comprimir(
                f.read_bytes()):
            malos.append(destino(f))
    sobran = [p for p in salida.rglob("*") if p.is_file()
              and p not in esperados]
    return malos + [f"sobra {p.relative_to(salida)}" for p in sobran]


def main(argv: list[str]) -> int:
    if argv[:1] == ["--comprobar"]:
        malos = al_dia()
        print("\n".join(malos) or "data/ al día")
        return 1 if malos else 0
    total = [0, 0]
    for ruta, crudo, gz in empaquetar():
        print(f"{ruta:24} {crudo:6} B → {gz:5} B")
        total[0] += crudo
        total[1] += gz
    print(f"{'total':24} {total[0]:6} B → {total[1]:5} B")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
