import { test } from "node:test";
import assert from "node:assert/strict";
import { aplicarMensaje } from "../../web/panel-mqtt/placas.js";
import { calladas } from "./calladas.js";

test("solo avisa de las que dicen online y callan", () => {
  const p = new Map();
  aplicarMensaje(p, "libro/a/estado", "online", 0);
  aplicarMensaje(p, "libro/b/estado", "online", 50000);
  aplicarMensaje(p, "libro/c/estado", "offline", 0);
  assert.deepEqual(calladas(p, 70000), ["a"]);
  assert.deepEqual(calladas(p, 60000), []);       // justo en el límite
  assert.deepEqual(calladas(p, 200000), ["a", "b"]);
});
