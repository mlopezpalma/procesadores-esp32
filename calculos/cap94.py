"""Anexo E (método y reproducibilidad), el mismo en todos los tomos: cuántos
proyectos y entornos se han compilado, cuántas pruebas hay y cuántos
decodificadores, arneses C++, hojas PRUEBA.md, figuras y cálculos tiene el
repositorio, que comparten los cinco tomos, y cuántos de ellos son de cada
tomo.

Imprime un único JSON {clave: texto ya formateado} que el maquetador
sustituye como {=cap94.clave}. Ningún número del anexo se teclea a mano:
  - la compilación se lee de evidencia-compilacion.json, que escribe el
    banco simulador/caso021_compilar.py (una fila por proyecto y entorno);
  - las pruebas se cuentan con «pytest --collect-only» sobre
    repo/python/tests, de modo que cada caso parametrizado cuenta una vez
    por juego de datos, igual que al ejecutarlas;
  - los límites de cada tomo se leen del esquema («Tomo N, capítulos a–b»).
Claves sin prefijo: todo el repositorio. Claves tN_…: solo el tomo N (un
proyecto, figura o cálculo es del tomo si el número con que empieza su
nombre está en sus capítulos). Clave t345_…: los tomos 3, 4 y 5 juntos (la
columna de los anexos de los tomos 1 y 2, montados antes que los demás).
"""
import json
import re
import subprocess
import sys
from pathlib import Path

LIBRO = Path(__file__).resolve().parents[2]
REPO = LIBRO / "repo"
TOMOS: dict = {}
for t, a, b in re.findall(r"Tomo (\d), capítulos (\d+)[–-](\d+)", (LIBRO / "esquema.md").read_text("utf-8")):
    TOMOS.setdefault(int(t), (int(a), int(b)))   # la primera aparición: la lista de «Tamaño y tomos»
if sorted(TOMOS) != [1, 2, 3, 4, 5]:
    raise SystemExit(f"el esquema no da los cinco tomos: {TOMOS}")


def capitulo(nombre: str):
    m = re.match(r"\d+", nombre)
    return int(m.group(0)) if m else None


def de(nombre: str, tomos) -> bool:
    n = capitulo(nombre)
    return n is not None and any(TOMOS[t][0] <= n <= TOMOS[t][1] for t in tomos)


todas = json.loads((LIBRO / "evidencia-compilacion.json").read_text("utf-8"))["resultados"]
hojas_todas = [p.parent.name for p in (REPO / "proyectos").glob("*/PRUEBA.md")]
figuras_todas = [p.name for p in (REPO / "figuras").glob("*.py") if capitulo(p.name)]
calculos_todos = [p.stem[3:] for p in (REPO / "calculos").glob("cap*.py") if p.stem != "cap94"]


def cifras(tomos) -> dict:
    filas = [r for r in todas if de(r["proyecto"], tomos)]
    proyectos = {r["proyecto"] for r in filas}
    ok = sum(1 for r in filas if r["ok"])
    return {
        "proyectos": str(len(proyectos)),
        "compilaciones": str(len(filas)),
        "compilaciones_ok": str(ok),
        "fallos": str(len(filas) - ok),
        "hojas_prueba": str(sum(1 for h in hojas_todas if de(h, tomos))),
        "figuras": str(sum(1 for f in figuras_todas if de(f, tomos))),
        "calculos": str(sum(1 for c in calculos_todos if de(c, tomos))),
    }


salida = cifras(TOMOS)   # todo el repositorio
for clave, tomos in {"t1": [1], "t2": [2], "t3": [3], "t4": [4], "t5": [5], "t345": [3, 4, 5]}.items():
    salida.update({f"{clave}_{k}": v for k, v in cifras(tomos).items()})

RE_VAR = re.compile(r"esp32(s2|s3|c3|c6|h2)?")
# placas comerciales cuyo nombre no dice el chip (hoja de datos de cada placa)
PLACAS = {"jczn_2432s028r": "esp32", "m5stack-cores3": "esp32s3", "lilygo-t-display-s3": "esp32s3"}


def variante(proyecto: str, entorno: str) -> str:
    """El entorno «maestro-esp32c6» o «esp32s3_depura» es de la variante C6 o S3; si el nombre
    del entorno no lo dice («cyd»), se mira la placa que declara su platformio.ini."""
    m = RE_VAR.search(entorno)
    if m:
        return m.group(0)
    import configparser
    c = configparser.ConfigParser(interpolation=None, strict=False)
    c.read([REPO / d / proyecto / "platformio.ini" for d in ("proyectos", "soluciones")], encoding="utf-8")
    placa = c.get(f"env:{entorno}", "board", fallback="") or c.get("env", "board", fallback="")
    m = RE_VAR.search(placa.replace("-", ""))
    if m:
        return m.group(0)
    if placa in PLACAS:
        return PLACAS[placa]
    # cualquier otra placa: el chip lo dice su definición en la plataforma (boards/<placa>.json, build.mcu)
    import glob, json as _json
    for f in glob.glob(str(Path.home() / ".platformio" / "platforms" / "espressif32*" / "boards" / f"{placa}.json")):
        mcu = _json.loads(Path(f).read_text()).get("build", {}).get("mcu", "")
        if RE_VAR.fullmatch(mcu):
            return mcu
    raise SystemExit(f"no sé de qué variante es {proyecto}:{entorno} (placa «{placa}»)")


filas = [r for r in todas if de(r["proyecto"], TOMOS)]
por_entorno, por_variante = {}, {}
for r in filas:
    por_entorno.setdefault(r["entorno"], set()).add(r["proyecto"])
    por_variante.setdefault(variante(r["proyecto"], r["entorno"]), set()).add(r["proyecto"])
proyectos = {r["proyecto"] for r in filas}

# Pruebas: pytest las cuenta como al ejecutarlas (sin escribir caché).
r = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q",
                    "-p", "no:cacheprovider", "tests"],
                   cwd=REPO / "python", capture_output=True, text=True)
m = re.search(r"(\d+) tests? collected", r.stdout)
if not m:
    raise SystemExit("pytest no ha podido recoger las pruebas:\n"
                     + (r.stdout + r.stderr)[-800:])
decod = [p.stem for p in (REPO / "python" / "decodificadores").glob("*.py")
         if p.stem not in {"__init__", "__main__", "base", "senal"}]

salida.update({
    "entornos_distintos": str(len(por_entorno)),
    "media_entornos": f"{len(filas) / len(proyectos):.1f}".replace(".", ","),
    "pruebas": m.group(1),
    "archivos_prueba": str(len(list((REPO / "python" / "tests").glob("test_*.py")))),
    "arneses": str(len(list((REPO / "python" / "tests").glob("arnes_*.cpp")))),
    "decodificadores": str(len(decod)),
})
for v, ps in sorted(por_variante.items()):
    salida[f"proy_{v}"] = str(len(ps))
print(json.dumps(salida, ensure_ascii=False))
