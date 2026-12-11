"""Anexo B de los tomos 4 y 5: paquetes del PC (Python, npm, bibliotecas web por CDN e imágenes de Docker) con su
versión.

No se teclea ninguna versión: se leen de los archivos del repositorio que las fijan (requisitos.txt, package.json,
compose.yaml, URL de CDN y órdenes `pip install x==y` de los programas y de los capítulos del tomo). Cada fila dice qué
capítulos del tomo usan el paquete. Si un mismo paquete aparece con dos versiones distintas, el script falla: el
libro no puede fijar dos versiones del mismo paquete.

Claves t4_… para los capítulos 49-64 (Tomo 4) y t5_… para los 65-80 (Tomo 5). Imprime un JSON {clave: tabla Markdown};
el anexo la incluye con {=cap91.clave}.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
LIBRO = REPO.parent


def capitulos_que_citan(*claves: str) -> list[int]:
    TEXTOS = TEXTOS_TOMO[0]
    return sorted(n for n, t in TEXTOS.items() if any(c.lower() in t.lower() for c in claves if c))


def caps(lista: list[int]) -> str:
    return ", ".join(str(n) for n in lista)


def unico(versiones: dict[str, dict[str, set[str]]]) -> None:
    for nombre, por_version in versiones.items():
        if len(por_version) > 1:
            raise SystemExit(f"{nombre} aparece con varias versiones: {sorted(por_version)}")


TEXTOS_TOMO: list[dict[int, str]] = [{}]


def tablas(A: int, B: int, excluir: set[str], relleno_npm: str, todas_docker: bool) -> dict[str, str]:
    """Tablas de los capítulos A-B. excluir: carpetas de python/ que no cuentan (en el Tomo 4, las de cámara y
    visión, que son del Tomo 5); relleno_npm: capítulo que se pone a un nodo de Node-RED que ningún texto nombra;
    todas_docker: si entran las imágenes que ningún capítulo del tomo nombra."""

    TEXTOS = TEXTOS_TOMO[0] = {int(p.name[:2]): p.read_text(encoding="utf-8")
              for p in (LIBRO / "capitulos").glob("[0-9][0-9]-*.md") if A <= int(p.name[:2]) <= B}
    for p in (LIBRO / "soluciones").glob("[0-9][0-9].md"):
        if A <= int(p.name[:2]) <= B:
            TEXTOS[int(p.name[:2])] = TEXTOS.get(int(p.name[:2]), "") + "\n" + p.read_text(encoding="utf-8")


    # --- Python: pip ------------------------------------------------------------------------------------------------
    RE_PIN = re.compile(r"(?<![\w.-])([A-Za-z][A-Za-z0-9_.-]*)==(\d[0-9A-Za-z.]*[0-9A-Za-z])")
    pip: dict[str, dict[str, set[str]]] = {}
    fuentes = [REPO / "python" / "esp32pc" / "requisitos.txt"]
    fuentes += [] if "camara" in excluir else [REPO / "python" / "camara" / "requisitos.txt"]
    fuentes += [p for p in (REPO / "python").rglob("*.py") if not (excluir & set(p.parts))]
    fuentes += list((REPO / "apps" / "panel").glob("*.py")) + list((REPO / "apps" / "panel").glob("*.yml"))
    for f in fuentes:
        for nombre, ver in RE_PIN.findall(f.read_text(encoding="utf-8")):
            pip.setdefault(nombre.lower(), {}).setdefault(ver, set()).add(str(f.relative_to(REPO)))
    for n, t in TEXTOS.items():
        for nombre, ver in RE_PIN.findall(t):
            pip.setdefault(nombre.lower(), {}).setdefault(ver, set()).add(f"capítulo {n}")
    unico(pip)
    # «`paquete` 1.2.3» en el texto: si ya está fijado, la versión debe coincidir; si no, entra si algún programa lo importa
    RE_CITA = re.compile(r"`([a-z][a-z0-9_-]*)` \(?(\d+\.\d+\.\d+)")
    NPM = json.loads((REPO / "node-red" / "package.json").read_text(encoding="utf-8"))["dependencies"]
    IMPORTS = "\n".join(p.read_text(encoding="utf-8") for p in (REPO / "python").rglob("*.py"))
    for n, t in TEXTOS.items():
        for nombre, ver in RE_CITA.findall(t):
            conocido = pip.get(nombre) or ({NPM[nombre]: set()} if nombre in NPM else None)
            if conocido is not None:
                if ver not in conocido:
                    raise SystemExit(f"capítulo {n}: {nombre} {ver}, pero el repositorio fija {sorted(conocido)}")
            elif re.search(rf"^\s*(from|import) {nombre.replace('-', '_')}\b", IMPORTS, re.M):
                pip.setdefault(nombre, {}).setdefault(ver, set()).add(f"capítulo {n}")
    esphome = json.loads((REPO / "esphome" / "compilacion.json").read_text(encoding="utf-8"))["esphome"]
    if "esphome" in pip and esphome not in pip["esphome"]:
        raise SystemExit(f"esphome: el capítulo fija {sorted(pip['esphome'])} y la compilación usó {esphome}")

    ALIAS = {"paho-mqtt": "paho", "pyside6-essentials": "pyside6"}   # cómo los nombra el texto
    NOMBRE_PIP = {"pyside6-essentials": "PySide6-Essentials"}
    filas_py = ["| Paquete (pip) | Versión | Capítulos | Dónde se fija |", "|---|---|---|---|"]
    for nombre in sorted(pip):
        ver, donde = next(iter(pip[nombre].items()))
        usados = capitulos_que_citan(nombre, nombre.replace("-", "_"), ALIAS.get(nombre, ""))
        if not usados:
            continue   # fijado en un programa de otro tomo
        archivos = sorted(d for d in donde if not d.startswith("capítulo"))
        preferido = [a for a in archivos if a.endswith("requisitos.txt")] or [a for a in archivos if "tests" not in a] or archivos
        donde_txt = f"`{preferido[0]}`" if preferido else "el capítulo"
        filas_py.append(f"| {NOMBRE_PIP.get(nombre, nombre)} | {ver} | {caps(usados)} | {donde_txt} |")

    # --- npm: nodos de Node-RED -------------------------------------------------------------------------------------
    paquete = json.loads((REPO / "node-red" / "package.json").read_text(encoding="utf-8"))
    filas_npm = ["| Paquete (npm) | Versión | Capítulos |", "|---|---|---|"]
    for nombre, ver in sorted(paquete["dependencies"].items()):
        if not re.fullmatch(r"\d+\.\d+\.\d+", ver):
            raise SystemExit(f"node-red/package.json: {nombre} sin versión exacta ({ver})")
        if capitulos_que_citan(nombre) or relleno_npm:
            filas_npm.append(f"| {nombre} | {ver} | {caps(capitulos_que_citan(nombre)) or relleno_npm} |")

    # --- bibliotecas web cargadas desde un CDN ----------------------------------------------------------------------
    RE_CDN = re.compile(r"https://(?:unpkg\.com|cdn\.jsdelivr\.net/npm|cdnjs\.cloudflare\.com/ajax/libs)/([@\w.-]+?)@(\d[\w.]*)/")
    web: dict[str, dict[str, set[str]]] = {}
    for f in sorted((REPO / "web").rglob("*")):
        if f.suffix in {".html", ".js"} and "pruebas" not in f.parts and "node_modules" not in f.parts:
            for nombre, ver in RE_CDN.findall(f.read_text(encoding="utf-8")):
                web.setdefault(nombre, {}).setdefault(ver, set()).add(f.parent.name)
    unico(web)
    filas_web = ["| Biblioteca (CDN) | Versión | Capítulos | Páginas |", "|---|---|---|---|"]
    for nombre in sorted(web):
        ver, carpetas = next(iter(web[nombre].items()))
        usados = capitulos_que_citan(*[f"web/{c}" for c in carpetas])
        propias = sorted(c for c in carpetas if capitulos_que_citan(f"web/{c}"))
        if usados:
            filas_web.append(f"| {nombre} | {ver} | {caps(usados)} | " + ", ".join(f"`web/{c}`" for c in propias) + " |")

    # --- imágenes de Docker -----------------------------------------------------------------------------------------
    filas_doc = ["| Imagen | Etiqueta | Capítulos | Carpeta |", "|---|---|---|---|"]
    imagenes = []
    for f in sorted((REPO / "infra").glob("*/compose.yaml")):
        for img in re.findall(r"^\s*image:\s*(\S+)", f.read_text(encoding="utf-8"), re.M):
            nombre, _, etiqueta = img.rpartition(":")
            if not etiqueta or etiqueta == "latest" or not re.match(r"\d", etiqueta):
                raise SystemExit(f"{f.relative_to(REPO)}: imagen sin versión fija ({img})")
            imagenes.append((nombre, etiqueta, f))
    for nombre, etiqueta, f in sorted(imagenes):
        carpeta = str(f.parent.relative_to(REPO))
        usados = capitulos_que_citan(carpeta + '/')
        if usados or todas_docker:
            filas_doc.append(f"| {nombre} | {etiqueta} | {caps(usados)} | " f"`{carpeta}`" + " |")

    return {"python": "\n".join(filas_py), "npm": "\n".join(filas_npm),
            "web": "\n".join(filas_web), "docker": "\n".join(filas_doc),
            "esphome": esphome, "n_python": str(len(filas_py) - 2),
            "n_npm": str(len(filas_npm) - 2), "n_docker": str(len(filas_doc) - 2)}


t4 = tablas(49, 64, {"camara", "vision"}, "63", True)
t5 = tablas(65, 80, set(), "", False)
print(json.dumps({**{f"t4_{k}": v for k, v in t4.items()}, **{f"t5_{k}": v for k, v in t5.items()}}, ensure_ascii=False))
