// Página del mando del robot 75a por Web Bluetooth: conecta, manda la
// orden del joystick a 10 Hz mientras lo pulsas y muestra el estado
// que notifica el robot. Contexto seguro y gesto del usuario, como
// en el capítulo de páginas web.
import { SERVICIO, ORDEN, ESTADO, codificarOrden, decodificarEstado,
         joystick } from "./protocolo.js";

const $ = (id) => document.getElementById(id);
let orden = null, vw = { v: 0, w: 0 }, pulsado = false;

async function conectar() {
  if (!navigator.bluetooth) {
    $("aviso").textContent = "Sin Web Bluetooth: usa Chrome o Edge.";
    return;
  }
  const disp = await navigator.bluetooth.requestDevice({
    filters: [{ services: [SERVICIO] }] });
  disp.addEventListener("gattserverdisconnected", () => {
    orden = null;
    $("aviso").textContent = "Desconectado: el robot se para.";
  });
  const serv = await (await disp.gatt.connect())
    .getPrimaryService(SERVICIO);
  orden = await serv.getCharacteristic(ORDEN);
  const estado = await serv.getCharacteristic(ESTADO);
  estado.addEventListener("characteristicvaluechanged", (ev) => {
    const e = decodificarEstado(ev.target.value);
    $("estado").textContent =
      e.nombre + (e.motivo ? ` (${e.motivo})` : "");
    $("datos").textContent = `v ${e.v.toFixed(2)} m/s · láser ` +
      (e.dObst === null ? "libre" : e.dObst.toFixed(2) + " m") +
      ` · batería ${e.bateria.toFixed(2)} V`;
  });
  await estado.startNotifications();
  $("aviso").textContent = "Conectado.";
}

async function enviar(tipo, v = 0, w = 0) {
  if (orden) {
    await orden.writeValueWithoutResponse(codificarOrden(tipo, v, w));
  }
}

// El joystick: un cuadrado; el centro es «quieto»
const zona = $("joystick");
function mover(ev) {
  const r = zona.getBoundingClientRect();
  const dx = (2 * (ev.clientX - r.left)) / r.width - 1;
  const dy = (2 * (ev.clientY - r.top)) / r.height - 1;
  const lim = (x) => Math.max(-1, Math.min(1, x));
  vw = joystick(lim(dx), lim(dy));
}
zona.addEventListener("pointerdown", (ev) => {
  pulsado = true;
  mover(ev);
});
zona.addEventListener("pointermove", (ev) => {
  if (pulsado) mover(ev);
});
for (const fin of ["pointerup", "pointerleave", "pointercancel"]) {
  zona.addEventListener(fin, () => {
    pulsado = false;
    vw = { v: 0, w: 0 };
  });
}
// 10 Hz: el robot se para si pasan 500 ms sin órdenes del mando
setInterval(() => { if (pulsado) enviar("mando", vw.v, vw.w); }, 100);

$("conectar").addEventListener("click", () => conectar().catch((e) => {
  $("aviso").textContent = "Error: " + e.message;
}));
for (const b of document.querySelectorAll("button[data-orden]")) {
  b.addEventListener("click", () => enviar(b.dataset.orden));
}
