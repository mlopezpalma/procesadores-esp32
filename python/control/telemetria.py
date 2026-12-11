"""Telemetría del lazo de velocidad del proyecto 26b.

Pide un escalón a la placa, lo registra y lo dibuja. Formato que manda
la placa (una línea por muestra, a 1 kHz):
    # escalon 10.000 kp=0.6000 ki=40.0000 kd=0.00000 tf=0.0050 aw=1 ...
    n,ref,w,u,calculo_us
    0,0.000,0.0000,0.000,38
    ...
    # fin
Uso (desde repo/python):
    python -m control.telemetria --puerto /dev/ttyUSB0 --escalon 10
    python -m control.telemetria --archivo escalon.csv
    python -m control.telemetria --simular --escalon 10   (sin placa)
Guarda el registro (.csv) y la figura (.png) y escribe las métricas.
"""
from __future__ import annotations

import argparse
import re
import sys
import time
from pathlib import Path

import numpy as np

from .motor import MOTOR_EJEMPLO
from .pid import PID, metricas, simular_velocidad

COLUMNAS = ("n", "ref", "w", "u", "calculo_us")


def leer_registro(lineas) -> dict:
    """Convierte las líneas del escalón en arrays; ignora el resto."""
    cabecera, filas = {}, []
    for ln in lineas:
        ln = ln.strip()
        if ln.startswith("# escalon"):
            cabecera = dict(re.findall(r"(\w+)=([-\d.]+)", ln))
            filas = []                    # empieza un registro nuevo
        elif ln.startswith("# fin"):
            break
        elif ln[:1].isdigit():
            partes = ln.split(",")
            if len(partes) == len(COLUMNAS):
                filas.append([float(x) for x in partes])
    if not filas:
        raise ValueError("no hay muestras de escalón en el registro")
    datos = dict(zip(COLUMNAS, np.array(filas).T))
    dt = float(cabecera.get("dt_ms", 1.0)) * 1e-3
    datos["t"] = datos["n"] * dt
    datos["cabecera"] = {k: float(v) for k, v in cabecera.items()}
    return datos


def registro_simulado(escalon: float, kp=0.6, ki=40.0, kd=0.0,
                      tf=0.005, cpr=1320, ventana=10,
                      dt=1e-3) -> list[str]:
    """Las líneas que mandaría la placa, hechas con el modelo."""
    c = PID(kp, ki, kd, dt, -12, 12, tf=tf)

    def ref(t):
        return escalon if t >= 0.1 - 1e-12 else 0.0

    d = simular_velocidad(MOTOR_EJEMPLO, c, ref, 1.0, dt,
                          cuentas_por_vuelta=cpr, ventana=ventana)
    lineas = [f"# escalon {escalon:.3f} kp={kp:.4f} ki={ki:.4f} "
              f"kd={kd:.5f} tf={tf:.4f} aw=1 dt_ms={dt * 1e3:.1f} "
              f"ventana={ventana}", ",".join(COLUMNAS)]
    for j in range(len(d["t"])):
        lineas.append(f"{j},{d['r'][j]:.3f},{d['w_med'][j]:.4f},"
                      f"{d['u'][j]:.3f},0")
    return lineas + ["# fin"]


def registro_de_placa(puerto: str, escalon: float,
                      baudios: int = 921600) -> list[str]:
    """Manda «e <escalon>» a la placa y lee hasta «# fin»."""
    import serial  # pyserial

    with serial.Serial(puerto, baudios, timeout=0.2) as s:
        time.sleep(2.0)           # la placa se reinicia al abrir
        s.reset_input_buffer()
        s.write(f"e {escalon}\n".encode())
        lineas, limite = [], time.time() + 5.0
        while time.time() < limite:
            ln = s.readline().decode(errors="replace")
            if ln:
                lineas.append(ln)
                if ln.startswith("# fin"):
                    break
    return lineas


def dibujar(datos: dict, salida: Path) -> Path:
    """Velocidad (con la referencia) y tensión frente al tiempo."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    t = datos["t"] * 1e3
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 3.4),
                                 sharex=True)
    a1.plot(t, datos["ref"], color="0.6", ls="--", label="referencia")
    a1.plot(t, datos["w"], color="black", lw=0.9, label="medida")
    a1.set_ylabel("ω (rad/s)")
    a1.legend(fontsize=7, frameon=False)
    a2.plot(t, datos["u"], color="black", lw=0.9)
    a2.set_ylabel("u (V)")
    a2.set_xlabel("t (ms)")
    fig.tight_layout()
    fig.savefig(salida, dpi=300)
    plt.close(fig)
    return salida


def resumen(datos: dict) -> dict[str, float]:
    """Métricas del escalón, desde la primera referencia no nula."""
    i0 = int(np.argmax(datos["ref"] != 0))
    m = metricas(datos["t"], datos["w"], float(datos["ref"][-1]),
                 float(datos["t"][i0]))
    m["calculo_max_us"] = float(datos["calculo_us"].max())
    return m


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Escalón del lazo 26b")
    fuente = ap.add_mutually_exclusive_group(required=True)
    fuente.add_argument("--puerto", help="/dev/ttyUSB0, COM5…")
    fuente.add_argument("--archivo", type=Path, help="registro .csv")
    fuente.add_argument("--simular", action="store_true")
    ap.add_argument("--escalon", type=float, default=10.0)
    ap.add_argument("--salida", type=Path, default=Path("escalon"))
    a = ap.parse_args(argv)
    if a.archivo:
        lineas = a.archivo.read_text(encoding="utf-8").splitlines()
    elif a.simular:
        lineas = registro_simulado(a.escalon)
    else:
        lineas = registro_de_placa(a.puerto, a.escalon)
    datos = leer_registro(lineas)
    if not a.archivo:
        texto = "\n".join(ln.rstrip() for ln in lineas) + "\n"
        a.salida.with_suffix(".csv").write_text(texto, "utf-8")
    png = dibujar(datos, a.salida.with_suffix(".png"))
    m = resumen(datos)
    print(f"sobreoscilación {m['sobreoscilacion']:.1f} %, "
          f"subida {m['subida'] * 1e3:.0f} ms, "
          f"establecimiento {m['establecimiento'] * 1e3:.0f} ms, "
          f"error final {m['error_final']:.3f} rad/s, "
          f"cálculo máx. {m['calculo_max_us']:.0f} µs -> {png}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
