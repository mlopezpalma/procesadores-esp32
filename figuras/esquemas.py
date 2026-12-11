"""Esquemas de montaje y diagramas de aplicación de los proyectos del libro, dibujados desde un YAML.

Cada proyecto puede llevar en su carpeta:
  conexiones.yaml   esquema eléctrico de montaje (placa, módulos, componentes y redes); un montaje grande se
                    parte en conexiones-<parte>.yaml (p. ej. -logica y -potencia), cada uno con su figura
                    (en el capítulo: :::esquema proyectos/<p>/<parte>)
  aplicacion.yaml   diagrama de bloques de la aplicación (qué habla con qué y por dónde)

El esquema usa etiquetas de red, como los esquemas profesionales: la placa a la izquierda con los pines que se usan,
los módulos a la derecha y, entre ambos, las resistencias, LED, diodos, condensadores y transistores. Dos pines con
la misma etiqueta están unidos. GND y las tensiones de alimentación se dibujan con su símbolo.

conexiones.yaml:
  titulo: Dos dispositivos en el mismo bus I2C
  placa: {id: ESP32, nombre: ESP32 DevKitC, variante: esp32}
  modulos:
    - {id: BME280, nombre: Módulo BME280, pines: [VCC, GND, SCL, SDA, SDO]}
  componentes:                      # opcional
    - {tipo: resistencia, id: R1, valor: "4,7 kΩ", entre: [3V3, SDA]}   # valores con coma, entre comillas
    - {tipo: led, id: D1, entre: [LED_A, GND]}            # ánodo, cátodo
    - {tipo: diodo, id: D2, entre: [VMOT, BOBINA]}        # ánodo, cátodo
    - {tipo: condensador, id: C1, valor: "100 nF", entre: [3V3, GND]}
    - {tipo: npn, id: Q1, pines: {B: BASE, C: BOBINA, E: GND}}
    - {tipo: nmos, id: Q2, pines: {G: PUERTA, D: CARGA, S: GND}}
  pines_fijos:                        # opcional: pines que impone el hardware y el código no asigna, con su motivo
    GPIO25: DAC canal 1, fijo en el ESP32
  codigo: [../../esphome/estacion.yaml]   # opcional: código que no es C++ (ESPHome); sus GPIOnn cuentan como asignados
  redes:
    SDA: [ESP32.GPIO21, BME280.SDA]
    3V3: [ESP32.3V3, BME280.VCC]
    GND: [ESP32.GND, BME280.GND, BME280.SDO]

aplicacion.yaml:
  titulo: Dos sensores I2C leídos y mostrados en el PC
  nodos:                             # columna (0, 1, 2…) y fila opcionales
    - {id: s, texto: "BME280\\nMPU6050", col: 0}
    - {id: e, texto: "ESP32", col: 1, destacado: true}   # grupo: "ESP32" enmarca varios nodos (p. ej. los núcleos)
    - {id: pc, texto: "PC\\nmonitor serie", col: 2}
  enlaces:
    - [s, e, I2C a 400 kHz]
    - [e, pc, USB · 115 200 baudios]

Uso: python esquemas.py [carpeta_de_proyecto …]   (sin argumentos: todos los proyectos y soluciones)
Salida: figuras/png/esq-<proyecto>.png y figuras/png/app-<proyecto>.png
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import schemdraw
import schemdraw.elements as elm
import yaml

AQUI = Path(__file__).resolve().parent
REPO = AQUI.parent
PNG = AQUI / "png"
ALIMENTACION = re.compile(r"^(\d+V\d*|VCC|VIN|VBAT|VBUS|VMOT|VDD|\+\d+V)$", re.I)
schemdraw.config(fontsize=9, lw=1.1, color="black", font="DejaVu Sans")


def _es_alim(red: str) -> bool:
    return bool(ALIMENTACION.match(red))


def redes_de(cfg: dict) -> dict[str, str]:
    """«ID.PIN» → nombre de la red; comprueba que cada pin está declarado una sola vez."""
    pin_red: dict[str, str] = {}
    for red, pines in (cfg.get("redes") or {}).items():
        for p in pines:
            if p in pin_red:
                raise ValueError(f"{p} está en dos redes: {pin_red[p]} y {red}")
            pin_red[p] = str(red)
    return pin_red


# ---------- símbolos (IEC, en pulgadas; el terminal 1 arriba y el 2 abajo, en x = 0) ----------
def _simbolo(ax, tipo: str, x: float, y1: float, y2: float):
    """Dibuja un bipolo vertical entre (x, y1) arriba y (x, y2) abajo."""
    import matplotlib.patches as mp
    ym = (y1 + y2) / 2
    if tipo == "resistencia":
        ax.plot([x, x], [y1, ym + .12], "k-", lw=1); ax.plot([x, x], [ym - .12, y2], "k-", lw=1)
        ax.add_patch(mp.Rectangle((x - .045, ym - .12), .09, .24, fill=False, lw=1))
    elif tipo == "condensador":
        ax.plot([x, x], [y1, ym + .03], "k-", lw=1); ax.plot([x, x], [ym - .03, y2], "k-", lw=1)
        for yy in (ym + .03, ym - .03):
            ax.plot([x - .09, x + .09], [yy, yy], "k-", lw=1.4)
    elif tipo in ("diodo", "led"):   # ánodo arriba, cátodo abajo
        ax.plot([x, x], [y1, ym + .07], "k-", lw=1); ax.plot([x, x], [ym - .07, y2], "k-", lw=1)
        ax.add_patch(mp.Polygon([(x - .07, ym + .07), (x + .07, ym + .07), (x, ym - .06)], closed=True,
                                fill=(tipo == "diodo"), facecolor="black", edgecolor="black", lw=1))
        ax.plot([x - .07, x + .07], [ym - .07, ym - .07], "k-", lw=1.2)
        if tipo == "led":
            for dy in (0, -.06):
                ax.annotate("", xy=(x + .2, ym + .1 + dy), xytext=(x + .09, ym + .01 + dy),
                            arrowprops=dict(arrowstyle="->", lw=.7, color="black"))


def _transistor(ax, tipo: str, x: float, yc: float, yb: float, ye: float):
    """Transistor con colector/drenador arriba (yc), base/puerta a la izquierda (yb) y emisor/fuente abajo (ye)."""
    ax.plot([x - .25, x - .08], [yb, yb], "k-", lw=1)                     # base o puerta
    if tipo in ("npn", "pnp"):
        ax.plot([x - .08, x - .08], [yb - .11, yb + .11], "k-", lw=1.6)
        ax.plot([x - .08, x + .05], [yb + .05, yb + .13], "k-", lw=1)
        ax.annotate("", xy=(x + .05, yb - .13) if tipo == "npn" else (x - .08, yb - .05),
                    xytext=(x - .08, yb - .05) if tipo == "npn" else (x + .05, yb - .13),
                    arrowprops=dict(arrowstyle="-|>", lw=.8, color="black", mutation_scale=7))
        ax.plot([x + .05, x + .05], [yb + .13, yc], "k-", lw=1); ax.plot([x + .05, x + .05], [yb - .13, ye], "k-", lw=1)
    else:
        ax.plot([x - .08, x - .08], [yb - .11, yb + .11], "k-", lw=1)       # puerta aislada
        ax.plot([x - .04, x - .04], [yb - .13, yb + .13], "k-", lw=1.6)
        for yy in (yb + .1, yb - .1):
            ax.plot([x - .04, x + .05], [yy, yy], "k-", lw=1)
        ax.annotate("", xy=(x - .04, yb - .1) if tipo == "nmos" else (x + .05, yb - .1),
                    xytext=(x + .05, yb - .1) if tipo == "nmos" else (x - .04, yb - .1),
                    arrowprops=dict(arrowstyle="-|>", lw=.8, color="black", mutation_scale=7))
        ax.plot([x + .05, x + .05], [yb + .1, yc], "k-", lw=1); ax.plot([x + .05, x + .05], [yb - .1, ye], "k-", lw=1)


def dibujar_esquema(cfg: dict, salida: Path) -> Path:
    """Placa a la izquierda, piezas (módulos y componentes) a la derecha y, entre ambas, una pista vertical por red."""
    import matplotlib.pyplot as plt
    pin_red = redes_de(cfg)
    placa = cfg["placa"]
    PASO, PISTA, ANCHO_PLACA, ANCHO_MOD = .19, .155, 1.05, 1.1
    TERM = {"resistencia": 2, "condensador": 2, "diodo": 2, "led": 2, "npn": 3, "pnp": 3, "nmos": 3, "pmos": 3}

    # pines de la placa, de arriba abajo: alimentación, GPIO por número, masa
    usados = [p.split(".", 1)[1] for p in pin_red if p.split(".", 1)[0] == placa["id"]]
    orden = sorted(usados, key=lambda p: (0 if _es_alim(p) else 2 if p == "GND" else 1, int(re.sub(r"\D", "", p) or 0), p))
    conexiones: dict[str, list[tuple[float, str]]] = {}   # red → [(y, «placa»|«pieza»)]
    y = 0.0
    pins_placa = {}
    for p in orden:
        y -= PASO
        pins_placa[p] = y
        conexiones.setdefault(pin_red[f"{placa['id']}.{p}"], []).append((y, "placa"))
    alto_placa = -y + PASO

    # piezas de la derecha
    piezas = []
    yp = -PASO / 2   # medio paso de desfase: un cable de pieza nunca va a la altura de uno de la placa
    for m in cfg.get("modulos") or []:
        pines = [p for p in m["pines"] if f"{m['id']}.{p}" in pin_red]
        if piezas:
            yp -= PASO   # renglón para el nombre del módulo
        ys = {}
        for p in pines:
            yp -= PASO
            ys[p] = yp
            conexiones.setdefault(pin_red[f"{m['id']}.{p}"], []).append((yp, "pieza"))
        piezas.append(("modulo", m, ys, [p for p in m["pines"] if p not in ys]))
        yp -= PASO * 2   # hueco entre piezas, múltiplo del paso para mantener el desfase
    # columna izquierda, bajo la placa: bipolos en la rejilla de pasos enteros (la de la placa), para que sus cables
    # nunca coincidan con los de la derecha, que van en la de medio paso
    yl = -(len(orden) + 2) * PASO
    for c in cfg.get("componentes") or []:
        t = c["tipo"]
        if TERM.get(t) == 2:
            a, b = c["entre"]
            izquierda = yl > yp   # a la columna que vaya menos llena
            y0 = yl if izquierda else yp
            y1, y2 = y0 - PASO, y0 - PASO * 3   # pasos enteros: cada columna conserva su rejilla
            conexiones.setdefault(str(a), []).append((y1, "pieza"))
            conexiones.setdefault(str(b), []).append((y2, "pieza"))
            piezas.append(("bipolo_izq" if izquierda else "bipolo", c, {"1": y1, "2": y2}, []))
            if izquierda:
                yl = y2 - PASO
            else:
                yp = y2 - PASO
        elif TERM.get(t) == 3:
            pn = c["pines"]
            k = ("C", "B", "E") if t in ("npn", "pnp") else ("D", "G", "S")
            yc, yb, ye = yp - PASO, yp - PASO * 2, yp - PASO * 3
            for term, yy in zip(k, (yc, yb, ye)):
                conexiones.setdefault(str(pn[term]), []).append((yy, "pieza"))
            piezas.append(("transistor", c, {"C": yc, "B": yb, "E": ye}, []))
            yp = ye - PASO
        else:
            raise ValueError(f"tipo de componente desconocido: {t}")

    # pistas: una por red, ordenadas por su primera aparición en la placa (menos cruces)
    redes = sorted(conexiones, key=lambda r: min((-yy for yy, q in conexiones[r] if q == "placa"), default=99))
    x0 = ANCHO_PLACA + .25
    xr = {r: x0 + i * PISTA for i, r in enumerate(redes)}
    x_piezas = x0 + len(redes) * PISTA + .25
    alto = max(alto_placa, -yp, -yl) + .5
    # ancho a la medida de los rótulos de la derecha (≈ 0,068 in por carácter a 8 pt)
    rotulos = [len(c.get("nombre", c["id"])) * .068 for k, c, *_ in piezas if k == "modulo"] + \
              [(len(", ".join(suel)) + 14) * .062 for k, c, ys, suel in piezas if k == "modulo" and suel] + \
              [.75 + len(c.get("id", "") + "  " + str(c.get("valor", ""))) * .068 for k, c, *_ in piezas if k != "modulo"]
    ancho = x_piezas + max([ANCHO_MOD] + rotulos) + .25
    largo_red = max([len(r) for r in redes if not (_es_alim(r) or r == "GND")] + [0]) * .075 + .15
    fig = plt.figure(figsize=(ancho, alto + .4 + largo_red))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(-.05, ancho - .05); ax.set_ylim(-alto, .4 + largo_red); ax.axis("off")
    fs = 8.6   # se imprime a tamaño real: nunca por debajo de 7 pt (regla del libro)
    # el título va en el pie de figura del libro, no dentro del dibujo

    # placa
    ax.add_patch(plt.Rectangle((0, -alto_placa), ANCHO_PLACA, alto_placa, fill=False, lw=1.2))
    ax.text(.04, .08, placa.get("nombre", placa["id"]), ha="left", va="bottom", fontsize=8, fontweight="bold")
    for p, yy in pins_placa.items():
        ax.text(ANCHO_PLACA - .05, yy, p, ha="right", va="center", fontsize=fs, family="DejaVu Sans Mono")
        ax.plot([ANCHO_PLACA, xr[pin_red[f"{placa['id']}.{p}"]]], [yy, yy], "k-", lw=1)

    # pistas, uniones y símbolos de alimentación
    for r, lst in conexiones.items():
        ys = [yy for yy, _ in lst]
        top, bot = max(ys), min(ys)
        x = xr[r]
        if _es_alim(r):
            top += .12
            ax.plot([x - .06, x + .06], [top, top], "k-", lw=1.2)
            ax.text(x + .08, top, r, ha="left", va="center", fontsize=fs, family="DejaVu Sans Mono")   # a la derecha de la barra
        if r == "GND":
            bot -= .1
            for k, w in enumerate((.09, .06, .03)):
                ax.plot([x - w, x + w], [bot - k * .03, bot - k * .03], "k-", lw=1)
        ax.plot([x, x], [bot, top], "k-", lw=1)
        for yy, _ in lst:
            if (sum(1 for y2, _ in lst if abs(y2 - yy) < 1e-6) > 1) or (bot < yy < top and len(lst) > 2) or \
               (bot < yy < top and (_es_alim(r) or r == "GND")):
                ax.plot([x], [yy], "ko", ms=2.6)
        if not (_es_alim(r) or r == "GND"):   # nombre de la red en la fila de arriba, unido a su pista por puntos
            ax.plot([x, x], [top, .02], color="0.55", lw=.6, ls=(0, (1, 2)))
            ax.text(x, .05, r, ha="center", va="bottom", fontsize=fs, family="DejaVu Sans Mono", rotation=90)

    # piezas
    for clase, c, ys, sueltos in piezas:
        if clase == "modulo":
            arriba, abajo = max(ys.values()) + PASO * .7, min(ys.values()) - PASO * .7
            ax.add_patch(plt.Rectangle((x_piezas, abajo), ANCHO_MOD, arriba - abajo, fill=False, lw=1.2))
            ax.text(x_piezas, arriba + .04, c.get("nombre", c["id"]), ha="left", va="bottom", fontsize=fs,
                    fontweight="bold")
            for p, yy in ys.items():
                ax.text(x_piezas + .05, yy, p, ha="left", va="center", fontsize=fs, family="DejaVu Sans Mono")
                ax.plot([xr[pin_red[f"{c['id']}.{p}"]], x_piezas], [yy, yy], "k-", lw=1)
            if sueltos:
                ax.text(x_piezas + .05, abajo - .08, "sin conectar: " + ", ".join(sueltos), fontsize=fs,
                        va="top", style="italic")
        elif clase == "bipolo_izq":
            xs = .22
            a, b = c["entre"]
            ax.plot([xs, xr[str(a)]], [ys["1"], ys["1"]], "k-", lw=1)
            ax.plot([xs, xr[str(b)]], [ys["2"], ys["2"]], "k-", lw=1)
            _simbolo(ax, c["tipo"], xs, ys["1"], ys["2"])
            ax.text(xs + .14, (ys["1"] + ys["2"]) / 2, c.get("id", "") + (f" {c['valor']}" if c.get("valor") else ""),
                    fontsize=fs, va="center")
        elif clase == "bipolo":
            xs = x_piezas + .25
            a, b = c["entre"]
            ax.plot([xr[str(a)], xs], [ys["1"], ys["1"]], "k-", lw=1)
            ax.plot([xr[str(b)], xs], [ys["2"], ys["2"]], "k-", lw=1)
            _simbolo(ax, c["tipo"], xs, ys["1"], ys["2"])
            ax.text(xs + .25, (ys["1"] + ys["2"]) / 2, c.get("id", "") + (f"  {c['valor']}" if c.get("valor") else ""),
                    fontsize=fs, va="center")
        else:
            xs = x_piezas + .45
            pn = c["pines"]
            k = ("C", "B", "E") if c["tipo"] in ("npn", "pnp") else ("D", "G", "S")
            ax.plot([xr[str(pn[k[0]])], xs + .05], [ys["C"], ys["C"]], "k-", lw=1)
            ax.plot([xr[str(pn[k[1]])], xs - .25], [ys["B"], ys["B"]], "k-", lw=1)
            ax.plot([xr[str(pn[k[2]])], xs + .05], [ys["E"], ys["E"]], "k-", lw=1)
            _transistor(ax, c["tipo"], xs, ys["C"], ys["B"], ys["E"])
            ax.text(xs + .2, ys["B"], c.get("id", "") + (f"  {c['valor']}" if c.get("valor") else ""), fontsize=fs, va="center")
    salida.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(salida, dpi=300)
    plt.close(fig)
    return salida


def dibujar_aplicacion(cfg: dict, salida: Path) -> Path:
    """Diagrama de bloques a tamaño de impresión (8 pt, como mucho 4,7 in de ancho). Los nodos van por columnas de
    izquierda a derecha; si no caben, el diagrama se gira y las columnas pasan a ser filas de arriba abajo."""
    import textwrap
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch, Rectangle
    FS, CW, LH, PAD = 8, .062, .145, .09           # letra, ancho medio de carácter y alto de línea (in)
    ANCHO_MAX = 4.7
    nodos = cfg["nodos"]
    por_id = {n["id"]: n for n in nodos}

    def caja(n):
        lineas = str(n["texto"]).split("\n")
        return max(.75, max(len(l) for l in lineas) * CW + 2 * PAD), len(lineas) * LH + 2 * PAD

    def etiqueta(e):
        return textwrap.fill(str(e[2]).replace("↔", "").strip(), 16) if len(e) > 2 and e[2] else ""

    cols: dict[int, list] = {}
    for n in nodos:
        cols.setdefault(int(n.get("col", 0)), []).append(n)
    orden = sorted(cols)
    tam = {n["id"]: caja(n) for n in nodos}
    lab = [etiqueta(e) for e in cfg["enlaces"]]
    hueco_h = max([.45] + [max(len(l) for l in t.split("\n")) * CW + .2 for t in lab if t])
    # horizontal
    anchos_col = [max(tam[n["id"]][0] for n in cols[c]) for c in orden]
    ancho_h = sum(anchos_col) + hueco_h * (len(orden) - 1)
    vertical = ancho_h + .5 > ANCHO_MAX   # .5 = márgenes del dibujo
    pos = {}
    if not vertical:
        x = 0.0
        for c, w in zip(orden, anchos_col):
            lista = cols[c]
            alto_col = sum(tam[n["id"]][1] for n in lista) + .35 * (len(lista) - 1)
            y = alto_col / 2
            for n in lista:
                h = tam[n["id"]][1]
                pos[n["id"]] = (x + w / 2, y - h / 2)
                y -= h + .35
            x += w + hueco_h
    else:
        hueco_v = max([.42] + [(t.count("\n") + 1) * LH + .18 for t in lab if t])
        y = 0.0
        filas = []
        for c in orden:   # una columna que no cabe a lo ancho se reparte en varias filas
            lista, actual, ancho = cols[c], [], 0.0
            for n in lista:
                w = tam[n["id"]][0]
                if actual and ancho + .3 + w > ANCHO_MAX - .5:
                    filas.append(actual); actual, ancho = [], 0.0
                actual.append(n); ancho += w + (.3 if len(actual) > 1 else 0)
            filas.append(actual)
        for lista in filas:
            alto_fila = max(tam[n["id"]][1] for n in lista)
            ancho_fila = sum(tam[n["id"]][0] for n in lista) + .3 * (len(lista) - 1)
            x = -ancho_fila / 2
            for n in lista:
                w = tam[n["id"]][0]
                pos[n["id"]] = (x + w / 2, y - alto_fila / 2)
                x += w + .3
            y -= alto_fila + hueco_v
    xs = [pos[k][0] - tam[k][0] / 2 for k in pos] + [pos[k][0] + tam[k][0] / 2 for k in pos]
    ys = [pos[k][1] - tam[k][1] / 2 for k in pos] + [pos[k][1] + tam[k][1] / 2 for k in pos]
    margen = .25
    x0, x1, y0, y1 = min(xs) - margen, max(xs) + margen, min(ys) - margen, max(ys) + margen
    fig = plt.figure(figsize=(x1 - x0, y1 - y0))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.axis("off")
    # grupos (marco discontinuo con su nombre)
    grupos: dict[str, list] = {}
    for n in nodos:
        if n.get("grupo"):
            grupos.setdefault(n["grupo"], []).append(n["id"])
    for nombre, ids in grupos.items():
        gx0 = min(pos[k][0] - tam[k][0] / 2 for k in ids) - .1; gx1 = max(pos[k][0] + tam[k][0] / 2 for k in ids) + .1
        gy0 = min(pos[k][1] - tam[k][1] / 2 for k in ids) - .1; gy1 = max(pos[k][1] + tam[k][1] / 2 for k in ids) + .22
        ax.add_patch(Rectangle((gx0, gy0), gx1 - gx0, gy1 - gy0, fill=False, ls="--", lw=.8))
        ax.text(gx0 + .05, gy1 - .03, nombre, fontsize=FS - .5, va="top", ha="left", fontweight="bold")
    for k, (cx, cy) in pos.items():
        w, h = tam[k]
        dest = por_id[k].get("destacado")
        ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h, boxstyle="round,pad=0,rounding_size=.06",
                                    fc="0.85" if dest else "white", ec="black", lw=1.4 if dest else .9))
        ax.text(cx, cy, por_id[k]["texto"], ha="center", va="center", fontsize=FS, linespacing=1.15)

    def borde(k, hacia):
        (cx, cy), (w, h) = pos[k], tam[k]
        dx, dy = hacia[0] - cx, hacia[1] - cy
        if abs(dx) * h > abs(dy) * w:
            return (cx + w / 2 * (1 if dx > 0 else -1), cy + dy * (w / 2) / abs(dx))
        return (cx + dx * (h / 2) / abs(dy) if dy else cx, cy + h / 2 * (1 if dy > 0 else -1))
    for e, t in zip(cfg["enlaces"], lab):
        a, b = e[0], e[1]
        pa, pb = borde(a, pos[b]), borde(b, pos[a])
        doble = (len(e) > 2 and "↔" in str(e[2])) or por_id[b].get("bidireccional")
        ax.annotate("", xy=pb, xytext=pa, arrowprops=dict(arrowstyle="<|-|>" if doble else "-|>", lw=.9,
                                                          color="black", mutation_scale=8, shrinkA=0, shrinkB=0))
        if t:
            mx, my = (pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2
            ax.text(mx, my, t, ha="center", va="center", fontsize=FS - .5, linespacing=1.1,
                    bbox=dict(fc="white", ec="none", pad=.6))
    salida.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(salida, dpi=300)
    plt.close(fig)
    return salida


def gpio_del_codigo(carpeta: Path) -> set[int]:
    """Números de GPIO que el código asigna: GPIO_NUM_n y GPIOn; constantes en mayúsculas (constexpr, const o #define)
    con un número o una tabla de números ({25, 26, 27}); y llamadas con nombres de pin conocidos."""
    texto = "\n".join(f.read_text(encoding="utf-8", errors="ignore") for f in carpeta.rglob("*")
                      if f.suffix in (".cpp", ".h", ".ino", ".hpp") and ".pio" not in f.parts)
    texto = re.sub(r"//[^\n]*", "", texto)
    nums = {int(m.group(1)) for m in re.finditer(r"(?:GPIO_NUM_|GPIO)(\d+)", texto)}
    for m in re.finditer(r"(?:constexpr|const|static)\s[^;=]*?\b([A-Z][A-Z0-9_]*)\s*(?:\[\s*\d*\s*\])*\s*=\s*(\{[^}]*\}|-?\d+)", texto):
        nums |= {int(x) for x in re.findall(r"-?\d+", m.group(2)) if int(x) >= 0}
    for m in re.finditer(r"(?:constexpr|const)\s[^;]*;", texto):   # declaraciones múltiples: A = 32, B = 33;
        nums |= {int(x) for x in re.findall(r"\b[A-Z][A-Z0-9_]*\s*=\s*(\d+)\b", m.group(0))}
        for tabla in re.findall(r"\b[A-Z][A-Z0-9_]*\s*\[[^\]]*\]\s*=\s*\{([^}]*)\}", m.group(0)):   # IN[3] = {25, 26, 27}
            nums |= {int(x) for x in re.findall(r"\b\d+\b", tabla)}
    for m in re.finditer(r"#define\s+[A-Z][A-Z0-9_]*\s+\(?\s*(\d+)\s*\)?\s*$", texto, re.M):
        nums.add(int(m.group(1)))
    for m in re.finditer(r"\b\w*(?:PIN|Pin|pin|SDA|SCL|MOSI|MISO|SCK|CS|TX|RX)\w*\s*=\s*(\d+)\b", texto):
        nums.add(int(m.group(1)))
    return nums


def comprobar(carpeta: Path) -> list[str]:
    """Los GPIO de cada esquema del proyecto deben aparecer como pines en su código."""
    fallos = []
    for _, y in esquemas_de(carpeta):
        fallos += _comprobar_uno(carpeta, yaml.safe_load(y.read_text(encoding="utf-8")))
    return fallos


def _comprobar_uno(carpeta: Path, cfg: dict) -> list[str]:
    pin_red = redes_de(cfg)
    placa = cfg["placa"]["id"]
    del_codigo = gpio_del_codigo(carpeta)
    fijos = cfg.get("pines_fijos") or {}   # {GPIO25: "DAC canal 1, fijo en el ESP32"}: el hardware los impone
    if not isinstance(fijos, dict) or any(not str(v).strip() for v in fijos.values()):
        return [f"{carpeta.name}: pines_fijos debe ser un diccionario pin → motivo"]
    del_codigo |= {int(re.sub(r"\D", "", k)) for k in fijos}
    for ruta in cfg.get("codigo") or []:   # código que no es C++: la configuración ESPHome de repo/esphome/
        arch = (carpeta / ruta).resolve()
        if not arch.is_file():
            return [f"{carpeta.name}: codigo apunta a {ruta}, que no existe"]
        texto = re.sub(r"#[^\n]*", "", arch.read_text(encoding="utf-8"))
        del_codigo |= {int(m.group(1)) for m in re.finditer(r"\bGPIO(\d+)\b", texto)}
    fallos = []
    for p in pin_red:
        ident, pin = p.split(".", 1)
        m = re.match(r"GPIO(\d+)\b", pin)   # también «GPIO18 (SCK)»
        if ident == placa and m and int(m.group(1)) not in del_codigo:
            fallos.append(f"{carpeta.name}: el esquema usa {pin} y el código no lo asigna")
    for m in cfg.get("modulos") or []:
        for p in m["pines"]:
            if not isinstance(p, str):
                fallos.append(f"{carpeta.name}: pin no textual en {m['id']}: {p!r}")
    return fallos


def esquemas_de(carpeta: Path) -> list[tuple[str, Path]]:
    """conexiones.yaml y, para partir un montaje grande, conexiones-<parte>.yaml (p. ej. -logica, -potencia)."""
    res = []
    for y in sorted(carpeta.glob("conexiones*.yaml")):
        suf = y.stem[len("conexiones"):].lstrip("-")
        res.append((suf, y))
    return res


def procesar(carpeta: Path) -> list[Path]:
    hechos = []
    for suf, y in esquemas_de(carpeta):
        cfg = yaml.safe_load(y.read_text(encoding="utf-8"))
        hechos.append(dibujar_esquema(cfg, PNG / f"esq-{carpeta.name}{'-' + suf if suf else ''}.png"))
    if (carpeta / "aplicacion.yaml").exists():
        cfg = yaml.safe_load((carpeta / "aplicacion.yaml").read_text(encoding="utf-8"))
        hechos.append(dibujar_aplicacion(cfg, PNG / f"app-{carpeta.name}.png"))
    return hechos


def main(args: list[str]) -> int:
    carpetas = [Path(a).resolve() for a in args] or sorted(
        p.parent for c in ("proyectos", "soluciones") for p in (REPO / c).glob("*/platformio.ini"))
    fallos = []
    for c in carpetas:
        for f in procesar(c):
            print(f.relative_to(REPO))
        fallos += comprobar(c)
    for f in fallos:
        print("NO  " + f)
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
