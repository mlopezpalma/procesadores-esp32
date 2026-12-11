"""Capítulo 7 — números calculados: planificador, inversión de prioridad, colas y watchdog.

Datos de configuración del núcleo Arduino-ESP32 3.3.13 (sdkconfig.h de cada chip):
CONFIG_FREERTOS_HZ = 1000, CONFIG_ESP_TASK_WDT_TIMEOUT_S = 5, CONFIG_ARDUINO_LOOP_STACK_SIZE = 8192.
Imprime un único JSON {clave: texto ya formateado}.
"""
import json


def es(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",")


r = {}
hz = 1000
r["tick"] = f"{es(1000 / hz, 0)} ms"
r["ms_100_ticks"] = "100"
# Inversión de prioridad (07b): BAJA trabaja 50 ms con el recurso; ALTA llega 10 ms después; MEDIA gasta 200 ms.
baja, retraso, media = 50, 10, 200
resto_baja = baja - retraso
r["inv_resto_baja"] = f"{resto_baja} ms"
r["inv_semaforo"] = f"≈ {resto_baja + media} ms"
r["inv_mutex"] = f"≈ {resto_baja} ms"
r["inv_factor"] = f"{es((resto_baja + media) / resto_baja, 0)}"
# Cola de 07a: 20 mensajes de struct Medida {uint32_t; int64_t; float} -> 4 + 4 relleno + 8 + 4 + 4 relleno = 24 bytes
tam = 24
r["cola_item"] = f"{tam} bytes"
r["cola_datos"] = f"{20 * tam} bytes"
r["cola_ms"] = f"{20 * 10} ms"
# Productor a 100 Hz; el consumidor imprime cada 100 medidas -> cada 1 s
r["bloque_s"] = "1 s"
# Pila: unidades
r["pila_loop"] = "8192 bytes"
# Watchdog
r["twdt"] = "5 s"
# Uso de CPU de una tarea periódica: 2 ms de trabajo cada 10 ms
r["uso_cpu_ej"] = f"{es(2 / 10 * 100, 0)} %"
# Prueba de planificabilidad de Liu y Layland para 3 tareas: n(2^(1/n) - 1)
n = 3
r["ll_3"] = f"≈ {es(n * (2 ** (1 / n) - 1) * 100, 1)} %"
import math
r["ll_inf"] = f"≈ {es(math.log(2) * 100, 1)} %"
# Ejemplo del texto: tres tareas con C/T = 1/10, 2/20, 5/50
U = 1 / 10 + 2 / 20 + 5 / 50
r["ll_ej_u"] = f"{es(U * 100, 0)} %"

# --- Números de las soluciones --------------------------------------------
r["e1_delay"] = f"{10 + 3} ms"
r["e1_until"] = "10 ms"
r["e2_bytes_idf"] = "1024 bytes"
r["e2_bytes_orig"] = f"{1024 * 4} bytes"
tareas = (("motor", 0.5, 2), ("sensores", 3, 20), ("pantalla", 15, 100))
total = 0
for nombre, c, tp in tareas:
    r[f"e9_u_{nombre}"] = f"{es(c / tp * 100, 0)} %"
    total += c / tp
r["e9_u_total"] = f"{es(total * 100, 0)} %"
b2, ret2, m2 = 30, 5, 100
r["e11_semaforo"] = f"≈ {b2 - ret2 + m2} ms"
r["e11_mutex"] = f"≈ {b2 - ret2} ms"


# --- Exploración cíclica (sección «Exploración cíclica de entradas y salidas», proyecto 07d) ---
# Modelos de los filtros, idénticos (aritmética entera incluida) a repo/lib/exploracion_libro.
# Una lectura por ciclo; la lectura 0 es la primera que ve el valor nuevo.
T_MS = 1.0          # periodo del ciclo
N_IGUALES = 5       # FiltroIguales<5>
W_MAYORIA = 5       # FiltroMayoria<5>: 2k+1 con k = 2
I_MAX, I_ALTO, I_BAJO = 8, 6, 2   # FiltroIntegrador<8, 6, 2>
M_MEDIA = 8         # MediaMovil<8>
S_EXP = 3           # Exponencial<3>: alfa = 1/8
FONDO = 4095        # ADC de 12 bits
REBOTE = [1, 0, 0, 1, 0]   # lecturas durante el rebote (hipótesis: dura < 5 ms, como en el capítulo 4)


def iguales(xs, n=N_IGUALES, estado=0):
    cuenta, out = 0, []
    for x in xs:
        if x == estado:
            cuenta = 0
        else:
            cuenta += 1
            if cuenta >= n:
                estado, cuenta = x, 0
        out.append(estado)
    return out


def mayoria(xs, w=W_MAYORIA, historia=0):
    out = []
    for x in xs:
        historia = ((historia << 1) | x) & ((1 << w) - 1)
        out.append(int(bin(historia).count("1") > w // 2))
    return out


def integrador(xs, maximo=I_MAX, alto=I_ALTO, bajo=I_BAJO, cuenta=0, estado=0):
    out = []
    for x in xs:
        if x and cuenta < maximo:
            cuenta += 1
        if not x and cuenta > 0:
            cuenta -= 1
        if cuenta >= alto:
            estado = 1
        if cuenta <= bajo:
            estado = 0
        out.append(estado)
    return out


def media_movil(xs, m=M_MEDIA, inicio=0):
    ventana, suma, i, out = [inicio] * m, inicio * m, 0, []
    for x in xs:
        suma = suma - ventana[i] + x
        ventana[i] = x
        i = (i + 1) % m
        out.append(suma // m)
    return out


def exponencial(xs, s=S_EXP, inicio=0):
    acc, out = inicio << s, []
    for x in xs:
        acc = acc - (acc >> s) + x
        out.append(acc >> s)
    return out


def primer_cambio(out, desde=0):
    return next(i for i, v in enumerate(out) if v != desde)


def transiciones(out, previo=0):
    n = 0
    for v in out:
        n += v != previo
        previo = v
    return n


def pico_max_rechazado(filtro):
    """Lecturas seguidas a 1, desde reposo, que el filtro todavía ignora."""
    n = 0
    while max(filtro([1] * (n + 1) + [0] * 40)) == 0:
        n += 1
    return n


def ms(i):
    return f"{es(i * T_MS, 0)} ms"


def lect(n):
    """n lecturas contadas desde la primera que ve el cambio, y su tiempo."""
    return f"{n} lecturas ({ms(n)})"


escalon = [1] * 40
rebote = REBOTE + [1] * 40
filtros_dig = {"ig": iguales, "may": mayoria, "int": integrador}
for k, fn in filtros_dig.items():
    i = primer_cambio(fn(escalon))
    r[f"x_{k}_lectura"] = f"{i + 1}.ª"
    r[f"x_{k}_ret"] = f"entre {es(i * T_MS, 0)} y {ms(i + 1)}"
    r[f"x_{k}_pico"] = f"{pico_max_rechazado(fn)}"
    out = fn(rebote)
    r[f"x_{k}_reb_ret"] = lect(primer_cambio(out) + 1)
    r[f"x_{k}_reb_tr"] = f"{transiciones(out)}"
# el integrador saturado tarda lo mismo en soltar
sat = integrador([0] * 40, cuenta=I_MAX, estado=1)
r["x_int_suelta"] = f"{primer_cambio(sat, 1) + 1}.ª"
r["x_reb_subidas"] = f"{sum(1 for a, b in zip([0] + rebote, rebote) if b and not a)}"
r["x_reb_lecturas"] = f"{len(REBOTE)}"
r["x_reb_patron"] = ", ".join(str(v) for v in REBOTE)
r["x_k"] = f"{W_MAYORIA // 2}"
r["x_frec_max_ig"] = f"{es(1000 / (2 * N_IGUALES * T_MS), 0)} Hz"
# analógicos: escalón de 0 a fondo de escala y pico de una lectura
esc_a = [FONDO] * 60
alfa = 1 / 2 ** S_EXP
r["x_alfa"] = f"1/{2 ** S_EXP}"
r["x_tau"] = f"≈ {es(-T_MS / math.log(1 - alfa), 1)} ms"
r["x_tau_aprox"] = f"{es(T_MS / alfa, 0)} ms"
r["x_mm_grupo"] = f"{es((M_MEDIA - 1) / 2 * T_MS, 1)} ms"
# Las cifras del texto salen del modelo en coma flotante (sin el
# redondeo entero del programa, que solo cambia el último código).
def mm_real(xs, m=M_MEDIA):
    v = [0.0] * m
    return [sum((v := v[1:] + [x])) / m for x in xs]


def ex_real(xs, a=alfa):
    y, out = 0.0, []
    for x in xs:
        y += a * (x - y)
        out.append(y)
    return out


for k, fn in (("mm", mm_real), ("ex", ex_real)):
    out = fn([1.0] * 60)
    for pc in (50, 90):
        i = next(j for j, v in enumerate(out) if v >= pc / 100 - 1e-12)
        r[f"x_{k}_{pc}"] = lect(i + 1)
    pico = fn([1.0] + [0.0] * 60)
    r[f"x_{k}_pico"] = f"{es(100 * max(pico), 1)} %"
    r[f"x_{k}_pico_1"] = ms(next(j for j, v in enumerate(pico) if v < 0.01))
    reb = fn([float(v) for v in REBOTE] + [1.0] * 60)
    r[f"x_{k}_reb_90"] = lect(next(j for j, v in enumerate(reb) if v >= 0.9 - 1e-12) + 1)
r["x_mm_pico_dura"] = ms(M_MEDIA)
# umbral analógico con histéresis
alto, bajo = int(0.70 * FONDO + 0.5), int(0.60 * FONDO + 0.5)
r["x_umbral_alto"] = f"{alto}"
r["x_umbral_bajo"] = f"{bajo}"
r["x_banda"] = f"{alto - bajo}"
r["x_pico_falsa"] = f"{es(100 * (0.70 - alfa), 1)} %"
# lógica: tareas de 10 y 100 ms, temporizador y parpadeo
r["x_ton_llamadas"] = f"{2000 // 10}"
r["x_parpadeo"] = f"{es(1000 / (2 * 100), 0)} Hz"
r["x_coinciden"] = f"{sum(1 for c in range(1000) if c % 10 == 1 and c % 100 == 5)}"
r["x_ciclos_240"] = f"{240_000:,}".replace(",", " ")
r["x_ciclos_160"] = f"{160_000:,}".replace(",", " ")
r["x_ciclos_96"] = f"{96_000:,}".replace(",", " ")
r["x_limite"] = "10 ms"
# sobrecarga: «c 1500» hace que cada ciclo dure algo más de 1,5 ms. El aviso que llega durante
# el ciclo se descarta, así que cada ciclo ocupa un número entero de periodos: ceil(dur / T).
dur = 1.5
per = math.ceil(dur / T_MS) * T_MS
r["x_sc_periodo"] = f"{es(per, 0)} ms"
r["x_sc_ciclos_s"] = f"{round(1000 / per)}"
r["x_sc_ton"] = f"{es(200 * 10 * per / 1000, 0)} s"
r["x_sc_cpu"] = f"≈ {es(100 * dur / per, 0)} %"

# --- Números de los ejercicios nuevos (12 a 18) ---
T12, N12 = 2.0, 8
i12 = primer_cambio(iguales([1] * 30, n=N12))
r["e12_ret"] = f"entre {es(i12 * T12, 0)} y {es((i12 + 1) * T12, 0)} ms"
r["e12_pico"] = f"{pico_max_rechazado(lambda xs: iguales(xs, n=N12))}"
r["e12_frec"] = f"{es(1000 / (2 * N12 * T12), 2)} Hz"
i13 = primer_cambio(mayoria([1] * 30, w=7))
r["e13_ret"] = f"entre {es(i13 * T_MS, 0)} y {ms(i13 + 1)}"
r["e13_pico"] = f"{pico_max_rechazado(lambda xs: mayoria(xs, w=7))}"
seq13 = [1, 0, 1, 0, 0, 1, 1, 1, 1, 1]
o13 = mayoria(seq13, w=7)
r["e13_salida"] = ", ".join(str(v) for v in o13)
r["e13_cambio"] = f"{primer_cambio(o13) + 1}.ª"
a14 = 1 / 16
r["e14_tau"] = f"≈ {es(-2 / math.log(1 - a14), 1)} ms"
r["e14_tau_aprox"] = f"{es(2 / a14, 0)} ms"
n90 = math.ceil(math.log(0.1) / math.log(1 - a14))
r["e14_n90"] = f"{n90}"
r["e14_t90"] = f"{es(n90 * 2, 0)} ms"
r["e14_pico"] = f"≈ {es(100 * a14, 2)} %"
seq15 = [1, 1, 0, 1, 1, 1, 0, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0]
o15 = integrador(seq15, maximo=10, alto=8, bajo=2)
r["e15_seq"] = ", ".join(str(v) for v in seq15)
r["e15_salida"] = ", ".join(str(v) for v in o15)
r["e15_on"] = f"{o15.index(1) + 1}.ª"
r["e15_off"] = f"{o15.index(0, o15.index(1)) + 1}.ª"
cuentas, c15 = [], 0
for x in seq15:
    c15 = min(c15 + 1, 10) if x else max(c15 - 1, 0)
    cuentas.append(c15)
r["e15_cuentas"] = ", ".join(str(v) for v in cuentas)
o15i = iguales(seq15)
r["e15_ig_on"] = f"{o15i.index(1) + 1}.ª"
r["e15_ig_off"] = f"{o15i.index(0, o15i.index(1)) + 1}.ª"
dur17 = 2.5
per17 = math.ceil(dur17 / T_MS) * T_MS
r["e17_periodo"] = f"{es(per17, 0)} ms"
r["e17_ciclos_s"] = f"≈ {round(1000 / per17)}"
r["e17_perdidos"] = f"≈ {1000 - round(1000 / per17)}"
r["e17_ton"] = f"{es(200 * 10 * per17 / 1000, 0)} s"
r["e17_cpu"] = f"≈ {es(100 * dur17 / per17, 0)} %"

if __name__ == "__main__":
    print(json.dumps(r, ensure_ascii=False))
