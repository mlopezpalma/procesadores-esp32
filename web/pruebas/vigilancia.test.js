// Pruebas de la lógica del panel de cámaras (capítulo 76).
import { test } from "node:test";
import assert from "node:assert/strict";
import { describir, nuevoEstado, partir, procesar, temaOrden }
  from "../vigilancia/vigilancia.js";

const bytes = (s) => new TextEncoder().encode(s);

test("los temas se parten y los ajenos se ignoran", () => {
  assert.deepEqual(partir("libro/a1b2c3/vigilancia/foto"),
                   { id: "a1b2c3", sub: "foto" });
  assert.equal(partir("libro/a1b2c3/temperatura"), null);
  assert.equal(partir("otro/a1/vigilancia/foto"), null);
  assert.equal(temaOrden("a1"), "libro/a1/vigilancia/orden");
});

test("estado, eventos y foto de una cámara", () => {
  const e = nuevoEstado();
  const b = "libro/cam1/vigilancia";
  procesar(e, `${b}/disponible`, bytes("online"));
  procesar(e, `${b}/estado`, bytes('{"armada":true,"persona":false}'));
  procesar(e, `${b}/evento`, bytes('{"evento":1,"tipo":"inicio",' +
    '"t":0,"p":0.87,"fotos":1,"dur_s":0}'));
  procesar(e, `${b}/foto`, new Uint8Array([0xff, 0xd8, 0xff]));
  procesar(e, `${b}/evento`, bytes('{"evento":1,"tipo":"fin",' +
    '"t":0,"p":0.10,"fotos":3,"dur_s":7}'));
  const c = e.camaras.cam1;
  assert.equal(c.disponible, "online");
  assert.equal(c.estado.armada, true);
  assert.equal(c.fotos, 1);
  assert.equal(c.eventos.length, 2);
  assert.equal(c.eventos[0].tipo, "fin");          // el más reciente
  assert.match(describir(c.eventos[0]), /fin, 7 s y 3 fotos/);
  assert.match(describir(c.eventos[1]), /sin hora .*p = 0\.87/);
});

test("un evento de tipo desconocido no entra y la lista se acota", () => {
  const e = nuevoEstado();
  const t = "libro/c/vigilancia/evento";
  assert.equal(procesar(e, t, bytes('{"tipo":"otro"}')), null);
  for (let i = 0; i < 60; i++)
    procesar(e, t, bytes(`{"evento":${i},"tipo":"inicio","t":0,` +
                         '"p":0.9,"fotos":1,"dur_s":0}'), 50);
  assert.equal(e.camaras.c.eventos.length, 50);
  assert.equal(e.camaras.c.eventos[0].evento, 59);
});
