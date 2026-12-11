// Pruebas de las funciones del mapa del rastreador 78a (capítulo 78).
import { test } from "node:test";
import assert from "node:assert/strict";
import { distancia, dentroPoligono, Rutas } from "../rastreador/geovalla.js";

test("un grado de latitud son unos 111,2 km", () => {
  assert.ok(Math.abs(distancia(41, 2, 42, 2) - 111195) < 1);
});

test("cruce de rayos con un cuadrado", () => {
  const c = [[41.0, 2.0], [41.0, 2.01], [41.01, 2.01], [41.01, 2.0]];
  assert.equal(dentroPoligono(c, 41.005, 2.005), true);
  assert.equal(dentroPoligono(c, 41.02, 2.005), false);
});

test("las rutas ignoran posiciones sin fijo y otros temas", () => {
  const r = new Rutas(2);
  assert.equal(r.meter("rastreador/a/alarma", "{}"), null);
  assert.equal(r.meter("rastreador/a/posicion",
                       '{"lat":1,"lon":2,"fijo":false}'), null);
  for (const k of [1, 2, 3]) {
    r.meter("rastreador/a/posicion", `{"lat":${k},"lon":0,"fijo":true}`);
  }
  assert.deepEqual(r.puntos.get("a"), [[2, 0], [3, 0]]);
});
