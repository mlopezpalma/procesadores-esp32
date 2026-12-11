// Pruebas de la lógica de las páginas (sin navegador).
import { test } from "node:test";
import assert from "node:assert/strict";
import { analizarTema, temaOrden, aplicarMensaje, comprobarUrl,
         SUSCRIPCIONES } from "../panel-mqtt/placas.js";
import { analizar, ordenLed, ordenPeriodo }
  from "../serie/protocolo.js";
import { temperatura, byteOrden, SERVICIO }
  from "../bluetooth/gatt45b.js";
import { direcciones, analizarEstado } from "../placa/direcciones.js";

test("temas del libro y temas ajenos", () => {
  assert.deepEqual(analizarTema("libro/a1b2c3/temperatura"),
                   { placa: "a1b2c3", que: "temperatura" });
  assert.equal(analizarTema("libro/a1b2c3/rele/set"), null);
  assert.equal(analizarTema("casa/a1/temperatura"), null);
  assert.equal(analizarTema("libro//estado"), null);
  assert.equal(temaOrden("a1b2c3"), "libro/a1b2c3/rele/set");
  assert.throws(() => temaOrden("a/#"));
  assert.ok(SUSCRIPCIONES.includes("libro/+/temperatura"));
});

test("el panel junta los mensajes de una placa", () => {
  const p = new Map();
  aplicarMensaje(p, "libro/a1/estado", "online", 1000);
  aplicarMensaje(p, "libro/a1/rele", "ON", 1100);
  aplicarMensaje(p, "libro/a1/temperatura", '{"temp":21.5,"n":7}',
                 1200);
  aplicarMensaje(p, "libro/a1/temperatura", '{"temp":22,"n":10}',
                 1300);
  const a = p.get("a1");
  assert.equal(a.estado, "online");
  assert.equal(a.rele, true);
  assert.equal(a.temp, 22);
  assert.equal(a.perdidos, 2);               // faltan el 8 y el 9
  assert.equal(a.historial.datos.length, 2);
  assert.equal(a.visto, 1300);
});

test("cargas rotas no cambian nada", () => {
  const p = new Map();
  assert.equal(aplicarMensaje(p, "libro/a1/temperatura", "{roto",
                              1), null);
  assert.equal(aplicarMensaje(p, "libro/a1/temperatura",
                              '{"temp":"x"}', 1), null);
  assert.equal(aplicarMensaje(p, "libro/a1/otra", "1", 1), null);
  assert.equal(p.size, 0);
});

test("URL del broker según la página", () => {
  assert.equal(comprobarUrl("ws://localhost:9001", "http:"), null);
  assert.equal(comprobarUrl("wss://b.ts.net/mqtt", "https:"), null);
  assert.match(comprobarUrl("ws://b:9001", "https:"), /wss/);
  assert.match(comprobarUrl("mqtt://b:1883", "http:"), /ws/);
  assert.match(comprobarUrl("no es url", "http:"), /válida/);
});

test("protocolo serie: órdenes y líneas", () => {
  assert.equal(ordenLed(true), "LED 1\n");
  assert.equal(ordenPeriodo(250), "PERIODO 250\n");
  assert.throws(() => ordenPeriodo(5), RangeError);
  assert.throws(() => ordenPeriodo("x"), RangeError);
  const m = analizar('{"t":5,"adc":100,"mv":80,"led":1}');
  assert.equal(m.tipo, "medida");
  assert.equal(m.led, true);
  assert.equal(analizar('{"chip":"ESP32-C3","periodo":100}').tipo,
               "info");
  assert.equal(analizar('{"error":"orden"}').tipo, "error");
  assert.equal(analizar("ets Jul 29 2019 12:21:46").tipo, "texto");
  assert.equal(analizar("{a medias").tipo, "texto");
});

test("GATT de 45b: temperatura en centésimas y sin dato", () => {
  const b = new DataView(new ArrayBuffer(2));
  b.setInt16(0, 2345, true);
  assert.equal(temperatura(b), 23.45);
  b.setInt16(0, -550, true);
  assert.equal(temperatura(b), -5.5);
  b.setInt16(0, -32768, true);
  assert.equal(temperatura(b), null);
  assert.equal(temperatura(new DataView(new ArrayBuffer(1))), null);
  assert.deepEqual([...byteOrden(true)], [1]);
  assert.match(SERVICIO, /^e0e50001-/);
});

test("direcciones: en la placa y desde el PC", () => {
  const enPlaca = direcciones({ host: "placa.local", search: "" });
  assert.equal(enPlaca.ws, "ws://placa.local/ws");
  assert.equal(enPlaca.remota, false);
  const pc = direcciones({ host: "localhost:8000",
                          search: "?placa=192.168.1.50" });
  assert.equal(pc.api, "http://192.168.1.50/api");
  assert.equal(pc.remota, true);
  assert.throws(() => direcciones({ host: "x",
                                    search: "?placa=a/b" }));
});

test("estado del WebSocket de 59c", () => {
  const e = analizarEstado(
    '{"t":1000,"temp":31.5,"rssi":-60,"led":true,"clientes":2}');
  assert.equal(e.temp, 31.5);
  assert.equal(e.led, true);
  assert.equal(analizarEstado('{"t":1,"led":1}'), null);
  assert.equal(analizarEstado("hola"), null);
});
