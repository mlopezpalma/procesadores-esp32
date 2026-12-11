// Pruebas del protocolo del mando del robot 75a (capítulo 75).
import { test } from "node:test";
import assert from "node:assert/strict";
import { codificarOrden, decodificarEstado, joystick }
  from "../robot/protocolo.js";

test("la orden del joystick va en cm/s y en 0,05 rad/s, con signo", () => {
  assert.deepEqual([...codificarOrden("mando", 0.25, -1.5)],
                   [0, 25, 256 - 30]);
  assert.deepEqual([...codificarOrden("mando", 9, 9)], [0, 127, 127]);
  assert.deepEqual([...codificarOrden("rearmar")], [4, 0, 0]);
});

test("el estado de 8 bytes se decodifica en little endian", () => {
  const b = new Uint8Array([2, 0, 0xfa, 0x00, 0x2c, 0x01, 0x5c, 0x2b]);
  const e = decodificarEstado(new DataView(b.buffer));
  assert.equal(e.nombre, "sigue la línea");
  assert.equal(e.v, 0.25);
  assert.equal(e.dObst, 0.3);
  assert.equal(e.bateria, 11.1);
  const libre = new Uint8Array([6, 1, 0, 0, 0xff, 0xff, 0, 0]);
  const f = decodificarEstado(new DataView(libre.buffer));
  assert.equal(f.dObst, null);
  assert.equal(f.motivo, "vuelco");
});

test("arriba es adelante y la derecha gira a la derecha", () => {
  const j = joystick(1, -1);
  assert.ok(j.v > 0 && j.w < 0);
});
