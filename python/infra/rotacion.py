"""Qué copias de seguridad se guardan y cuáles se borran.

Esquema «abuelo, padre e hijo»: de cada tipo de copia (mosquitto,
grafana, influx…) se guarda la más reciente de cada uno de los
últimos 7 días, de cada una de las últimas 4 semanas y de cada uno
de los últimos 6 meses. Todo lo demás sobra. Los nombres son los de
copia.sh: <tipo>-AAAAMMDD-hhmm(.tgz o carpeta).

    python3 rotacion.py guardadas/            # dice qué borraría
    python3 rotacion.py guardadas/ --borrar   # y lo borra
Solo usa la biblioteca estándar: funciona en cualquier Raspberry.
"""
from __future__ import annotations

import argparse
import re
import shutil
from collections import defaultdict
from datetime import datetime
from pathlib import Path

RE = re.compile(r"^(?P<tipo>[a-z-]+?)-(?P<f>\d{8}-\d{4})(\.tgz)?$")


def fecha(nombre: str):
    m = RE.match(nombre)
    if not m:
        return None, None
    return m["tipo"], datetime.strptime(m["f"], "%Y%m%d-%H%M")


def conservar(nombres, dias=7, semanas=4, meses=6) -> set[str]:
    """Nombres que se quedan; los que no siguen el patrón, también
    (no se borra lo que no se entiende)."""
    por_tipo = defaultdict(list)
    quedan = set()
    for n in nombres:
        tipo, f = fecha(n)
        if tipo is None:
            quedan.add(n)
        else:
            por_tipo[tipo].append((f, n))
    claves = (lambda f: f.date(), dias), \
             (lambda f: f.isocalendar()[:2], semanas), \
             (lambda f: (f.year, f.month), meses)
    for copias in por_tipo.values():
        copias.sort(reverse=True)            # la más nueva primero
        for clave, cuantas in claves:
            vistos = []
            for f, n in copias:
                k = clave(f)
                if k not in vistos:
                    if len(vistos) == cuantas:
                        break
                    vistos.append(k)
                    quedan.add(n)            # la más nueva de su grupo
    return quedan


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("carpeta", type=Path)
    ap.add_argument("--borrar", action="store_true")
    a = ap.parse_args()
    todos = [p.name for p in a.carpeta.iterdir()]
    quedan = conservar(todos)
    for n in sorted(set(todos) - quedan):
        p = a.carpeta / n
        print(("borro " if a.borrar else "sobra ") + n)
        if a.borrar:
            shutil.rmtree(p) if p.is_dir() else p.unlink()


if __name__ == "__main__":
    main()
