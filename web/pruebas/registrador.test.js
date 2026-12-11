// Pruebas de la lógica del panel del registrador (capítulo 77).
import { test } from "node:test";
import assert from "node:assert/strict";
import { bateria, nuevoEstado, ordenados, procesar }
  from "../registrador/registrador.js";

const ev = (clase, extra = {}) => JSON.stringify({
  clase, motivo: 0, n: 1, desp: 10, error: 0.5, rms_mg: 30,
  bat_mv: 3912, activo_ms: 1100, rssi: -60, perdidos: 0, ...extra });

test("eventos, estados y pasarela", () => {
  const e = nuevoEstado();
  const b = "libro/registrador/246f28000001";
  assert.equal(procesar(e, "libro/registrador/pasarela/disponible",
                        "online"), "pasarela");
  procesar(e, `${b}/evento`, ev("latido"), 1000);
  procesar(e, `${b}/evento`, ev("anomalia", { motivo: 3 }), 2000);
  procesar(e, `${b}/estado`, "anomalia");
  const n = e.nodos["246f28000001"];
  assert.equal(e.pasarela, "online");
  assert.equal(n.estado, "anomalia");
  assert.deepEqual(n.cuenta, { latido: 1, anomalia: 1, normal: 0 });
  assert.equal(n.ultimo.motivo, 3);
  assert.equal(n.visto, 2000);
});

test("se ignoran temas, nodos y estados que no son del registrador", () => {
  const e = nuevoEstado();
  assert.equal(procesar(e, "libro/a1b2c3/temperatura", "21"), null);
  assert.equal(procesar(e, "libro/registrador/xx/evento", ev("latido")),
               null);
  assert.equal(procesar(e, "libro/registrador/246f28000001/estado",
                        "raro"), null);
  assert.equal(procesar(e, "libro/registrador/246f28000001/evento",
                        ev("otra")), null);
});

test("orden de las tarjetas y batería con coma", () => {
  const e = nuevoEstado();
  for (const [id, est] of [["000000000003", "normal"],
                           ["000000000002", "sin_noticias"],
                           ["000000000001", "anomalia"],
                           ["000000000004", "normal"]])
    procesar(e, `libro/registrador/${id}/estado`, est);
  assert.deepEqual(ordenados(e).map((n) => n.id.slice(-1)),
                   ["1", "2", "3", "4"]);
  assert.equal(bateria(3912), "3,91 V");
  assert.equal(bateria(0), "sin medir");
});
