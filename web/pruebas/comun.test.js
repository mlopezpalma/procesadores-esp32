// Pruebas de los módulos comunes: node --test pruebas/*.test.js
import { test } from "node:test";
import assert from "node:assert/strict";
import { SeparadorLineas } from "../comun/lineas.js";
import { Historial } from "../comun/historial.js";
import { numero, hace } from "../comun/formato.js";
import { espera } from "../comun/reconexion.js";

test("una línea partida en tres trozos sale entera", () => {
  const s = new SeparadorLineas();
  assert.deepEqual(s.meter('{"t":1,'), []);
  assert.deepEqual(s.meter('"mv":5'), []);
  assert.deepEqual(s.meter('}\r\n{"t"'), ['{"t":1,"mv":5}']);
  assert.equal(s.resto, '{"t"');
});

test("varias líneas en un trozo; las vacías no cuentan", () => {
  const s = new SeparadorLineas();
  assert.deepEqual(s.meter("a\n\nb\r\nc"), ["a", "b"]);
});

test("una línea demasiado larga se descarta y no bloquea", () => {
  const s = new SeparadorLineas(8);
  assert.deepEqual(s.meter("x".repeat(20)), []);
  assert.equal(s.descartadas, 1);
  assert.deepEqual(s.meter("\nok\n"), ["ok"]);
});

test("el historial no pasa de su capacidad", () => {
  const h = new Historial(3);
  for (let i = 0; i < 10; i++) h.meter(i, i * 2);
  assert.equal(h.datos.length, 3);
  assert.deepEqual(h.datos[0], [7, 14]);
  assert.equal(h.ultimo(), 18);
});

test("trazado: extremos en los bordes y NaN ignorado", () => {
  const h = new Historial();
  h.meter(0, 10); h.meter(5, NaN); h.meter(10, 20);
  assert.equal(h.trazado(100, 50, 0), "0.0,50.0 100.0,0.0");
});

test("trazado: una serie constante va por el centro", () => {
  const h = new Historial();
  h.meter(0, 3); h.meter(1, 3);
  assert.equal(h.trazado(100, 50, 0), "0.0,25.0 100.0,25.0");
  assert.equal(new Historial().trazado(10, 10), "");
});

test("números con coma decimal y guion si no hay dato", () => {
  assert.equal(numero(21.456), "21,5");
  assert.equal(numero(-0.25, 2), "-0,25");
  assert.equal(numero(null), "—");
  assert.equal(numero(NaN), "—");
});

test("hace: segundos, minutos y horas", () => {
  assert.equal(hace(0, 4000), "hace 4 s");
  assert.equal(hace(0, 125000), "hace 2 min");
  assert.equal(hace(0, 7300000), "hace 2 h");
});

test("la espera crece al doble y respeta el tope", () => {
  const fijo = () => 1;                      // azar al máximo
  assert.equal(espera(0, 1000, 30000, fijo), 1000);
  assert.equal(espera(3, 1000, 30000, fijo), 8000);
  assert.equal(espera(10, 1000, 30000, fijo), 30000);
  assert.equal(espera(10, 1000, 30000, () => 0), 15000);
});
