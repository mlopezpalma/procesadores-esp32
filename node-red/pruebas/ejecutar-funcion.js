// Ejecuta el código de un nodo function de Node-RED fuera de
// Node-RED, para las pruebas (python/tests/test_node_red.py).
// Lee por la entrada estándar un JSON:
//   {codigo, mensajes: [msg…], env: {}, contexto: {}, flujo: {},
//    global: {}}
// y escribe {salidas: [lo que devolvió cada mensaje], contexto,
// flujo, global, avisos, errores}. Los Buffer viajan como
// {"__buffer": "base64"}. Imita lo justo del entorno de Node-RED:
// msg, node, context, flow, global, env y Buffer.
"use strict";

function aBuffer(v) {
    if (v && typeof v === "object") {
        if (typeof v.__buffer === "string") {
            return Buffer.from(v.__buffer, "base64");
        }
        for (const k of Object.keys(v)) v[k] = aBuffer(v[k]);
    }
    return v;
}

function deBuffer(k, v) {
    if (v && v.type === "Buffer" && Array.isArray(v.data)) {
        return { __buffer: Buffer.from(v.data).toString("base64") };
    }
    return v;
}

function almacen(datos) {
    return {
        get: (k) => datos[k],
        set: (k, v) => { datos[k] = v; },
        keys: () => Object.keys(datos),
    };
}

let texto = "";
process.stdin.on("data", (t) => { texto += t; });
process.stdin.on("end", async () => {
    const e = JSON.parse(texto);
    const ctx = e.contexto || {}, flj = e.flujo || {};
    const glb = e.global || {}, entorno = e.env || {};
    const avisos = [], errores = [], salidas = [];
    const node = {
        warn: (t) => avisos.push(String(t)),
        error: (t) => errores.push(String(t)),
        log: () => {}, status: () => {}, send: () => {}, done: () => {},
    };
    const env = { get: (k) => entorno[k] };
    const AsyncFunction = (async () => {}).constructor;
    const f = new AsyncFunction("msg", "node", "context", "flow",
        "global", "env", "Buffer", e.codigo);
    for (const m of e.mensajes) {
        salidas.push(await f(aBuffer(m), node, almacen(ctx),
            almacen(flj), almacen(glb), env, Buffer));
    }
    process.stdout.write(JSON.stringify({ salidas, contexto: ctx,
        flujo: flj, global: glb, avisos, errores }, deBuffer));
});
