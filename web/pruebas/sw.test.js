// El service worker se carga en un contexto falso de node para
// probar qué guarda y qué estrategia sigue con cada petición.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, existsSync } from "node:fs";
import vm from "node:vm";

const DIR = new URL("../pwa/", import.meta.url);
const codigo = readFileSync(new URL("sw.js", DIR), "utf8");
const oyentes = {};
const ctx = { self: { addEventListener: (n, f) => { oyentes[n] = f; },
                      location: { origin: "https://ej.ts.net" } },
              URL, Promise };
vm.createContext(ctx);
vm.runInContext(codigo, ctx);

test("atiende install, activate y fetch", () => {
  assert.deepEqual(Object.keys(oyentes).sort(),
                   ["activate", "fetch", "install"]);
});

test("estrategia de cada petición", () => {
  const e = (u) => ctx.estrategia(new URL(u), "https://ej.ts.net");
  assert.equal(e("https://ej.ts.net/pwa/app.js"), "cache-y-red");
  assert.equal(e("https://unpkg.com/mqtt@5.17.0/dist/mqtt.min.js"),
               "cache-primero");
  assert.equal(e("https://unpkg.com/mqtt@5.18.0/dist/mqtt.min.js"),
               "red");
});

test("todo lo local de la cáscara existe en el repositorio", () => {
  const cascara = vm.runInContext("CASCARA", ctx);
  for (const r of cascara) {
    if (r.startsWith("http") || r === "./") continue;
    assert.ok(existsSync(new URL(r, DIR)), r);
  }
});
