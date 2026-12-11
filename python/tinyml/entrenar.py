"""Entrena, cuantiza a int8 y exporta los modelos de los caps. 68 y 69.

Uso (necesita TensorFlow, que no hace falta para las pruebas):
    python -m tinyml.entrenar formas|objetos|gestos|vibraciones|todos

Para cada modelo:
1. genera los datos sintéticos de datos.py (semilla fija);
2. entrena en coma flotante con Keras y guarda la curva de aprendizaje;
3. cuantiza a int8 con un conjunto representativo (cuantización
   posterior al entrenamiento, entrada y salida int8);
4. mide la precisión del modelo flotante y la del int8 con el
   intérprete de TFLite sobre los datos de prueba;
5. exporta modelos/NOMBRE.tflite, NOMBRE.npz (para int8.py),
   NOMBRE_pruebas.npz (entradas y salidas de referencia), NOMBRE.json
   (métricas) y la cabecera C++ del proyecto de la placa.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np

from . import datos, exportar, fomo, int8

AQUI = Path(__file__).resolve().parent
MODELOS = AQUI / "modelos"
PROYECTOS = AQUI.parent.parent / "proyectos"
DESTINO = {
    "formas": "68a-formas-int8",
    "objetos": "68d-fomo-objetos",
    "gestos": "69b-gestos-imu",
    "vibraciones": "69c-vibraciones-anomalias"
}
N_REF = 200  # pruebas de referencia para pytest
N_PLACA = 6  # pruebas que viajan a la placa

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")


def _tf():
    import tensorflow as tf
    tf.keras.utils.set_random_seed(2026)
    tf.config.experimental.enable_op_determinism()
    return tf


def _convertir(tf, modelo, representativo, ruta):
    def rep():
        for x in representativo:
            yield [x[None].astype(np.float32)]

    # lote fijo de 1: así Flatten es un RESHAPE estático y no aparecen
    # SHAPE, STRIDED_SLICE ni PACK para calcular el tamaño del lote
    fijo = tf.keras.Sequential(
        [tf.keras.Input(modelo.input_shape[1:], batch_size=1)] + [
            tf.keras.layers.deserialize(tf.keras.layers.serialize(c))
            for c in modelo.layers
        ])
    fijo.set_weights(modelo.get_weights())
    conv = tf.lite.TFLiteConverter.from_keras_model(fijo)
    conv.optimizations = [tf.lite.Optimize.DEFAULT]
    conv.representative_dataset = rep
    conv.target_spec.supported_ops = [
        tf.lite.OpsSet.TFLITE_BUILTINS_INT8
    ]
    conv.inference_input_type = tf.int8
    conv.inference_output_type = tf.int8
    ruta.write_bytes(conv.convert())


def _tflite_int8(tf, ruta, x_q, referencia=False):
    """Salida int8 de TFLite para entradas ya cuantizadas."""
    tipo = (tf.lite.experimental.OpResolverType.BUILTIN_REF
            if referencia else tf.lite.experimental.OpResolverType.AUTO)
    it = tf.lite.Interpreter(model_path=str(ruta),
                             experimental_op_resolver_type=tipo)
    e = it.get_input_details()[0]
    s = it.get_output_details()[0]
    it.resize_tensor_input(e["index"], [1, *e["shape"][1:]])
    it.allocate_tensors()
    salida = []
    for x in x_q:
        it.set_tensor(e["index"], x.reshape(e["shape"]).astype(np.int8))
        it.invoke()
        salida.append(it.get_tensor(s["index"]).copy())
    return np.concatenate(salida).reshape(len(x_q), -1)


def _exportar(tf, nombre, modelo, x_rep, x_prueba, comentario):
    MODELOS.mkdir(exist_ok=True)
    ruta = MODELOS / f"{nombre}.tflite"
    _convertir(tf, modelo, x_rep, ruta)
    npz = MODELOS / f"{nombre}.npz"
    exportar.exportar_npz(ruta, npz)
    red = int8.Red(npz)
    xq = red.cuantizar(x_prueba)
    # referencia: los núcleos de referencia de TFLite (BUILTIN_REF), que
    # son los que imita red_int8; los optimizados del PC (AUTO) pueden
    # diferir en 1 unidad en algunas salidas, y se cuenta cuántas veces
    yq = _tflite_int8(tf, ruta, xq, referencia=True)
    yq_auto = _tflite_int8(tf, ruta, xq[:N_REF])
    dif = np.abs(yq_auto.astype(int) - yq[:N_REF])
    propia = red.inferir(xq[:N_REF])
    iguales = int(np.all(propia == yq[:N_REF], axis=1).sum())
    _exportar.auto = {
        "vectores_distintos": int((dif.max(1) > 0).sum()),
        "dif_max": int(dif.max())
    }
    print(
        f"{nombre}: int8.py = TFLite ref. en {iguales}/{N_REF}; "
        f"optimizados ≠ ref. en {(dif.max(1) > 0).sum()} "
        f"(máx. {dif.max()})"
    )
    np.savez_compressed(MODELOS / f"{nombre}_pruebas.npz",
                        x=xq[:N_REF],
                        y=yq[:N_REF])
    proy = PROYECTOS / DESTINO[nombre] / "include"
    proy.mkdir(parents=True, exist_ok=True)
    exportar.cabecera(nombre, ruta, npz, xq[:N_PLACA], yq[:N_PLACA],
                      proy / f"modelo_{nombre}.h", comentario)
    return red, xq, yq, iguales


def _historia(h):
    return {
        k: [round(float(v), 5) for v in vals]
        for k, vals in h.history.items()
    }


def _guardar(nombre, info):
    (MODELOS / f"{nombre}.json").write_text(json.dumps(
        info, ensure_ascii=False, indent=1),
                                            encoding="utf-8")


def _comunes(red, ruta, iguales):
    return {
        "bytes_tflite": ruta.stat().st_size,
        "parametros": red.parametros(),
        "macs": red.macs(),
        "tensores": red.tamanos(),
        "esc_ent": red.esc_ent,
        "cero_ent": red.cero_ent,
        "esc_sal": red.esc_sal,
        "cero_sal": red.cero_sal,
        "coinciden_int8py": iguales,
        "n_ref": N_REF,
        "tflite_optimizado": _exportar.auto
    }


def _confusion(verdad, pred, k):
    m = np.zeros((k, k), int)
    for v, p in zip(verdad, pred):
        m[v, p] += 1
    return m.tolist()


# ------------------------------------------------------------ formas
def formas():
    tf = _tf()
    L = tf.keras.layers
    x, y = datos.formas(8000)
    x = (x / 255.0).astype(np.float32)[..., None]
    xe, ye, xv, yv, xp, yp = x[:6000], y[:6000], x[6000:7000], y[
        6000:7000], x[7000:], y[7000:]
    m = tf.keras.Sequential([
        L.Input((32, 32, 1)),
        L.Conv2D(8, 3, padding="same", activation="relu"),
        L.MaxPooling2D(2),
        L.Conv2D(16, 3, padding="same", activation="relu"),
        L.MaxPooling2D(2),
        L.Flatten(),
        L.Dense(4)
    ])
    m.compile(
        "adam",
        tf.keras.losses.SparseCategoricalCrossentropy(from_logits=True),
        metrics=["accuracy"])
    h = m.fit(xe,
              ye,
              validation_data=(xv, yv),
              epochs=15,
              batch_size=64,
              verbose=2)
    acc_f = float((m.predict(xp, verbose=0).argmax(1) == yp).mean())
    red, xq, yq, ig = _exportar(
        tf, "formas", m, xe[:300], xp,
        "Clasificador de formas 32×32 en gris. Clases: " +
        ", ".join(datos.CLASES_FORMAS) + ".")
    pred = yq.argmax(1)
    info = _comunes(red, MODELOS / "formas.tflite", ig)
    info.update(clases=datos.CLASES_FORMAS,
                historia=_historia(h),
                precision_float=acc_f,
                precision_int8=float((pred == yp).mean()),
                n_entreno=len(xe),
                n_valid=len(xv),
                n_prueba=len(xp),
                confusion=_confusion(yp, pred, 4),
                etiquetas_prueba=yp[:N_PLACA].tolist())
    _guardar("formas", info)


# ----------------------------------------------------------- objetos
def objetos():
    tf = _tf()
    L = tf.keras.layers
    x, rej, cen = datos.objetos(4000)
    x = (x / 255.0).astype(np.float32)[..., None]
    pesos = np.where(rej > 0, 20.0, 1.0).astype(np.float32)  # como FOMO
    ne, nv = 3000, 3500
    m = tf.keras.Sequential([
        L.Input((96, 96, 1)),
        L.Conv2D(8, 3, strides=2, padding="same", activation="relu"),
        L.Conv2D(16, 3, strides=2, padding="same", activation="relu"),
        L.Conv2D(32, 3, strides=2, padding="same", activation="relu"),
        L.Conv2D(32, 3, padding="same", activation="relu"),
        L.Conv2D(3, 1)
    ])
    m.compile(
        "adam",
        tf.keras.losses.SparseCategoricalCrossentropy(from_logits=True),
        weighted_metrics=["accuracy"])
    h = m.fit(x[:ne],
              rej[:ne],
              sample_weight=pesos[:ne],
              validation_data=(x[ne:nv], rej[ne:nv], pesos[ne:nv]),
              epochs=25,
              batch_size=32,
              verbose=2)
    xp, cp = x[nv:], cen[nv:]
    red, xq, yq, ig = _exportar(
        tf, "objetos", m, x[:300], xp,
        "Detector tipo FOMO 96×96 → rejilla 12×12. "
        "Clases: " + ", ".join(datos.CLASES_OBJETOS) + ".")
    pf = tf.nn.softmax(m.predict(xp, verbose=0)).numpy()
    pq = int8.softmax(red.descuantizar(yq).reshape(-1, 12, 12, 3))
    res = {}
    for clave, prob in (("float", pf), ("int8", pq)):
        t = np.zeros(3, int)
        for p, v in zip(prob, cp):
            t += fomo.emparejar(fomo.centros(p, 0.5), v)
        pr, ex, f = fomo.f1(*t)
        res[clave] = {
            "vp": int(t[0]),
            "fp": int(t[1]),
            "fn": int(t[2]),
            "precision": pr,
            "exhaustividad": ex,
            "f1": f
        }
    info = _comunes(red, MODELOS / "objetos.tflite", ig)
    info.update(clases=datos.CLASES_OBJETOS,
                historia=_historia(h),
                deteccion=res,
                n_entreno=ne,
                n_valid=nv - ne,
                n_prueba=len(xp),
                objetos_prueba=int(sum(len(c) for c in cp)),
                peso_objeto=20.0)
    _guardar("objetos", info)


# ------------------------------------------------------------ gestos
def gestos():
    tf = _tf()
    L = tf.keras.layers
    xf, y = datos.gestos(5000)
    x = datos.normalizar_gesto(xf)[:, :, None, :]  # (n, 64, 1, 6)
    xe, ye, xv, yv, xp, yp = x[:3500], y[:3500], x[3500:4250], y[
        3500:4250], x[4250:], y[4250:]
    m = tf.keras.Sequential([
        L.Input((64, 1, 6)),
        L.Conv2D(8, (5, 1), padding="same", activation="relu"),
        L.MaxPooling2D((2, 1)),
        L.Conv2D(16, (5, 1), padding="same", activation="relu"),
        L.MaxPooling2D((2, 1)),
        L.Flatten(),
        L.Dense(16, activation="relu"),
        L.Dense(len(datos.CLASES_GESTOS))
    ])
    m.compile(
        "adam",
        tf.keras.losses.SparseCategoricalCrossentropy(from_logits=True),
        metrics=["accuracy"])
    h = m.fit(xe,
              ye,
              validation_data=(xv, yv),
              epochs=30,
              batch_size=64,
              verbose=2)
    acc_f = float((m.predict(xp, verbose=0).argmax(1) == yp).mean())
    red, xq, yq, ig = _exportar(
        tf, "gestos", m, xe[:300], xp,
        "Gestos: 64 muestras a 50 Hz × 6 ejes. Clases: "
        + ", ".join(datos.CLASES_GESTOS) + ".")
    pred = yq.argmax(1)
    info = _comunes(red, MODELOS / "gestos.tflite", ig)
    info.update(clases=datos.CLASES_GESTOS,
                historia=_historia(h),
                precision_float=acc_f,
                precision_int8=float((pred == yp).mean()),
                n_entreno=len(xe),
                n_valid=len(xv),
                n_prueba=len(xp),
                confusion=_confusion(yp, pred,
                                     len(datos.CLASES_GESTOS)),
                etiquetas_prueba=yp[:N_PLACA].tolist())
    _guardar("gestos", info)


# ------------------------------------------------------- vibraciones
def vibraciones():
    tf = _tf()
    L = tf.keras.layers
    sanas = datos.bandas(datos.vibraciones(4000, averia=0))
    mu, sigma = sanas[:3000].mean(0), sanas[:3000].std(0) + 1e-6
    z = ((sanas - mu) / sigma).astype(np.float32)
    ze, zv, zp = z[:3000], z[3000:3500], z[3500:]
    m = tf.keras.Sequential([
        L.Input((32, )),
        L.Dense(16, activation="relu"),
        L.Dense(6, activation="relu"),
        L.Dense(16, activation="relu"),
        L.Dense(32)
    ])
    m.compile("adam", "mse")
    h = m.fit(ze,
              ze,
              validation_data=(zv, zv),
              epochs=60,
              batch_size=64,
              verbose=2)
    senales = [
        datos.vibraciones(300, semilla=7, averia=a)
        for a in range(1, 4)
    ]
    averias = [((datos.bandas(v) - mu) / sigma).astype(np.float32)
               for v in senales]
    todas = np.concatenate([zv, zp] + averias)
    red, xq, yq, ig = _exportar(
        tf, "vibraciones", m, ze[:300], todas,
        "Autocodificador de vibraciones: 32 bandas → 32."
    )
    # error de reconstrucción del modelo int8 (entrada cuantizada)
    xr = (xq.astype(np.float64) - red.cero_ent) * red.esc_ent
    err = ((red.descuantizar(yq) - xr)**2).mean(1)
    nv_, np_ = len(zv), len(zp)
    ev, ep, resto = err[:nv_], err[nv_:nv_ + np_], err[nv_ + np_:]
    umbral = float(np.percentile(ev, 99.5))
    # segundo detector: el valor eficaz de la ventana (nivel global)
    crudas = datos.vibraciones(4000, averia=0)
    rms_v = datos.valor_eficaz(crudas[3000:3500])
    rms_p = datos.valor_eficaz(crudas[3500:])
    umbral_rms = float(1.2 * np.percentile(rms_v, 99.5))
    deteccion = {}
    for a in range(1, 4):
        e = resto[(a - 1) * 300:a * 300] > umbral
        r = datos.valor_eficaz(senales[a - 1]) > umbral_rms
        deteccion[datos.AVERIAS[a]] = {
            "autocodificador": float(e.mean()),
            "valor_eficaz": float(r.mean()),
            "cualquiera": float((e | r).mean())
        }
    np.savez_compressed(MODELOS / "vibraciones_errores.npz",
                        sano=ep,
                        **{
                            datos.AVERIAS[a]:
                            resto[(a - 1) * 300:a * 300]
                            for a in range(1, 4)
                        })
    info = _comunes(red, MODELOS / "vibraciones.tflite", ig)
    info.update(historia=_historia(h),
                umbral=umbral,
                umbral_rms=umbral_rms,
                falsas_alarmas=float((ep > umbral).mean()),
                falsas_alarmas_rms=float((rms_p > umbral_rms).mean()),
                deteccion=deteccion,
                mu=mu.tolist(),
                sigma=sigma.tolist(),
                n_entreno=len(ze),
                n_valid=len(zv),
                n_prueba_sano=len(zp),
                n_averia=300)
    _guardar("vibraciones", info)
    _cabecera_bandas(mu, sigma, umbral, umbral_rms)


def _cabecera_bandas(mu, sigma, umbral, umbral_rms):
    """Normalización y umbral, para include/normalizacion.h de 69c."""
    f = lambda v: ", ".join(f"{float(np.float32(a)):.9g}f"
                            for a in v)  # noqa: E731
    texto = (
        "// normalizacion.h — GENERADO por python/tinyml/entrenar.py.\n"
        "// Media y desviación de las 32 bandas de la máquina sana\n"
        "// y umbral del error de reconstrucción (percentil 99,5\n"
        "// de la validación).\n"
        "#pragma once\n"
        f"static const float banda_media[32] = {{{f(mu)}}};\n"
        f"static const float banda_desv[32] = {{{f(sigma)}}};\n"
        "static const float umbral_error = "
        f"{float(np.float32(umbral)):.9g}f;\n"
        "// Valor eficaz máximo de la máquina sana (g), con un 20 %\n"
        "// de margen.\n"
        "static const float umbral_rms = "
        f"{float(np.float32(umbral_rms)):.9g}f;\n"
    )
    (PROYECTOS / DESTINO["vibraciones"] / "include" /
     "normalizacion.h").write_text(texto, encoding="utf-8")


COMENTARIOS = {
    "formas":
    "Clasificador de formas 32×32 en gris.",
    "objetos":
    "Detector de objetos tipo FOMO 96×96 → rejilla 12×12.",
    "gestos":
    "Gestos con IMU: 64 muestras a 50 Hz × 6 ejes.",
    "vibraciones":
    "Autocodificador de vibraciones: 32 bandas → 32.",
}


def cabeceras():
    """Rehace las cabeceras C++ desde modelos/, sin TensorFlow."""
    for nombre, destino in DESTINO.items():
        info = json.loads(
            (MODELOS / f"{nombre}.json").read_text(encoding="utf-8"))
        ref = np.load(MODELOS / f"{nombre}_pruebas.npz")
        exportar.cabecera(
            nombre, MODELOS / f"{nombre}.tflite",
            MODELOS / f"{nombre}.npz", ref["x"][:N_PLACA],
            ref["y"][:N_PLACA],
            PROYECTOS / destino / "include" / f"modelo_{nombre}.h",
            COMENTARIOS[nombre], info.get("clases"),
            info.get("etiquetas_prueba"))


if __name__ == "__main__":
    pedidos = sys.argv[1:] or ["todos"]
    for p in (["formas", "objetos", "gestos", "vibraciones"]
              if "todos" in pedidos else pedidos):
        globals()[p]()
