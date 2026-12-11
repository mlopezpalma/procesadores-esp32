// node --test soluciones/59-e7-humedad/
import { test } from "node:test";
import assert from "node:assert/strict";
import { aplicarMensaje, SUSCRIPCIONES_H } from "./placas-humedad.js";

test("humedad válida, rota y fuera de rango", () => {
  const p = new Map();
  assert.equal(aplicarMensaje(p, "libro/a1/humedad", '{"hum":48.2}',
                              5), "a1");
  assert.equal(p.get("a1").hum, 48.2);
  assert.equal(aplicarMensaje(p, "libro/a1/humedad", '{"hum":140}',
                              6), null);
  assert.equal(aplicarMensaje(p, "libro/a1/humedad", "roto", 7), null);
  aplicarMensaje(p, "libro/a1/temperatura", '{"temp":20}', 8);
  assert.equal(p.get("a1").temp, 20);
  assert.ok(SUSCRIPCIONES_H.includes("libro/+/humedad"));
});
