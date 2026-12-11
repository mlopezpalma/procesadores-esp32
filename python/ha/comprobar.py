"""Capítulo 62 — Comprueba la configuración de Home Assistant del libro.

Sin Home Assistant instalado: lee los YAML de repo/homeassistant y
de repo/esphome y mira que cada entidad citada exista, que las
automatizaciones usen la sintaxis actual (triggers/actions) y que
los planos (blueprints) reciban sus entradas.
    python -m ha.comprobar        → lista de fallos (ninguno = bien)
"""
from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
HA = REPO / "homeassistant"
ESPHOME = REPO / "esphome"
DOMINIOS_ESPHOME = ("sensor", "binary_sensor", "switch", "cover",
                    "button", "number", "text_sensor", "light")
RE_ENTIDAD = re.compile(r"\b(?:sensor|binary_sensor|switch|cover|light|"
                        r"script|scene|automation|sun|number|button)"
                        r"\.[a-z0-9_]+\b")


class Etiqueta(str):
    """Valor de una etiqueta YAML de Home Assistant (!secret, !input…)."""
    def __new__(cls, etiqueta, valor):
        o = super().__new__(cls, valor)
        o.etiqueta = etiqueta
        return o


class Cargador(yaml.SafeLoader):
    pass


for _t in ("!include", "!include_dir_named", "!include_dir_merge_list",
           "!secret", "!input"):
    Cargador.add_constructor(
        _t, lambda c, n, t=_t: Etiqueta(t, c.construct_scalar(n)))


def leer(ruta: Path):
    return yaml.load(ruta.read_text(encoding="utf-8"), Cargador)


def slug(texto: str) -> str:
    """Como Home Assistant: sin acentos, minúsculas y «_»."""
    t = unicodedata.normalize("NFKD", texto)
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", "_", t).strip("_")


def _nombres(nodo):
    """Todos los «name» de un trozo de YAML de ESPHome."""
    if isinstance(nodo, dict):
        if "name" in nodo and isinstance(nodo["name"], str):
            yield nodo["name"]
        for k, v in nodo.items():
            if k != "name":
                yield from _nombres(v)
    elif isinstance(nodo, list):
        for v in nodo:
            yield from _nombres(v)


def entidades_esphome() -> dict[str, str]:
    """entidad → archivo, para cada placa de repo/esphome."""
    base = leer(ESPHOME / "comun" / "base.yaml")
    res = {}
    for arch in sorted(ESPHOME.glob("*.yaml")):
        if arch.name.startswith("secrets"):
            continue
        cfg = leer(arch)
        disp = slug(cfg["substitutions"]["nombre_visible"])
        for parte in (base, cfg):
            for dominio in DOMINIOS_ESPHOME:
                for p in parte.get(dominio) or []:
                    if p.get("platform") == "homeassistant":
                        continue          # no es suya: la lee de HA
                    for n in _nombres(p):
                        res[f"{dominio}.{disp}_{slug(n)}"] = arch.name
    return res


def entidades_homeassistant() -> dict[str, str]:
    """Las que crea la propia configuración de Home Assistant."""
    res = {"sun.sun": "integrada"}
    for a in leer(HA / "automatizaciones.yaml"):
        res[f"automation.{slug(a['alias'])}"] = "automatizaciones.yaml"
    for clave in leer(HA / "scripts.yaml"):
        res[f"script.{clave}"] = "scripts.yaml"
    for e in leer(HA / "scenes.yaml"):
        res[f"scene.{slug(e['name'])}"] = "scenes.yaml"
    for arch in sorted((HA / "paquetes").glob("*.yaml")):
        cfg = leer(arch)
        for bloque in cfg.get("template") or []:
            for dominio, lista in bloque.items():
                for e in lista:
                    res[f"{dominio}.{slug(e['name'])}"] = arch.name
        for r in cfg.get("rest") or []:
            for dominio in ("sensor", "binary_sensor"):
                for e in r.get(dominio) or []:
                    res[f"{dominio}.{slug(e['name'])}"] = arch.name
        for s in cfg.get("switch") or []:
            res[f"switch.{slug(s['name'])}"] = arch.name
    res["sensor.placa_ws_temperatura_interna"] = "libro_placa"
    res["switch.placa_ws_rele"] = "libro_placa"
    return res


def conocidas() -> dict[str, str]:
    return {**entidades_esphome(), **entidades_homeassistant()}


def citadas(nodo, donde: str):
    """(entidad, dónde) para cada entidad que aparece en el YAML."""
    if isinstance(nodo, dict):
        for k, v in nodo.items():
            if k == "action":             # switch.turn_on es una acción
                continue
            if isinstance(k, str) and RE_ENTIDAD.fullmatch(k):
                yield k, donde            # claves de una escena
            yield from citadas(v, donde)
    elif isinstance(nodo, list):
        for v in nodo:
            yield from citadas(v, donde)
    elif isinstance(nodo, str) and not isinstance(nodo, Etiqueta):
        for m in RE_ENTIDAD.finditer(nodo):
            yield m.group(0), donde


def fallos_automatizaciones() -> list[str]:
    fallos, ids = [], set()
    for a in leer(HA / "automatizaciones.yaml"):
        nombre = a.get("alias", "?")
        if not a.get("id") or a["id"] in ids:
            fallos.append(f"{nombre}: falta id o está repetido")
        ids.add(a.get("id"))
        if "use_blueprint" in a:
            fallos += fallos_plano(a["use_blueprint"], nombre)
            continue
        for clave in ("triggers", "actions"):
            if clave not in a:
                fallos.append(f"{nombre}: falta «{clave}»")
        for t in a.get("triggers", []):
            if "platform" in t or "trigger" not in t:
                fallos.append(f"{nombre}: disparador con sintaxis antigua")
        for ac in a.get("actions", []):
            if "service" in ac:
                fallos.append(f"{nombre}: «service:» antiguo; es «action:»")
    return fallos


def _entradas_usadas(nodo) -> set[str]:
    if isinstance(nodo, Etiqueta) and nodo.etiqueta == "!input":
        return {str(nodo)}
    if isinstance(nodo, dict):
        return set().union(*map(_entradas_usadas, nodo.values()), set())
    if isinstance(nodo, list):
        return set().union(*map(_entradas_usadas, nodo), set())
    return set()


def fallos_plano(uso: dict, nombre: str) -> list[str]:
    ruta = HA / "blueprints" / "automation" / uso["path"]
    if not ruta.exists():
        return [f"{nombre}: no existe el plano {uso['path']}"]
    plano = leer(ruta)
    entradas = plano["blueprint"]["input"]
    fallos = [f"{ruta.name}: usa !input {e} sin declararla"
              for e in _entradas_usadas(plano) - set(entradas)]
    dadas = set(uso.get("input") or {})
    fallos += [f"{nombre}: entrada {e} que el plano no tiene"
               for e in dadas - set(entradas)]
    fallos += [f"{nombre}: falta la entrada {e}"
               for e, d in entradas.items()
               if e not in dadas and "default" not in (d or {})]
    return fallos


def fallos_entidades() -> list[str]:
    ok = conocidas()
    fuentes = [HA / "automatizaciones.yaml", HA / "scripts.yaml",
               HA / "scenes.yaml", HA / "paneles" / "casa.yaml",
               ESPHOME / "pantalla-entrada.yaml",
               *sorted((HA / "paquetes").glob("*.yaml"))]
    fallos = []
    for f in fuentes:
        for ent, donde in citadas(leer(f), f.name):
            if ent not in ok:
                fallos.append(f"{donde}: {ent} no existe")
    return fallos


def fallos() -> list[str]:
    return fallos_automatizaciones() + fallos_entidades()


if __name__ == "__main__":
    lista = fallos()
    print("\n".join(lista) or f"bien: {len(conocidas())} entidades")
    sys.exit(1 if lista else 0)
