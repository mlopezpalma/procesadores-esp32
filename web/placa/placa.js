// Página que sirve el propio ESP32 (proyecto 59c). Abre un
// WebSocket con la placa, pinta la temperatura y manda el LED por
// la API REST. Si el WebSocket se cae, reintenta con espera
// creciente: una placa que se reinicia no deja la página muerta.
import { direcciones, analizarEstado } from "./direcciones.js";
import { Historial } from "../comun/historial.js";
import { numero } from "../comun/formato.js";
import { espera } from "../comun/reconexion.js";

const $ = (id) => document.getElementById(id);
const dir = direcciones(location);
const hist = new Historial(240);
let intento = 0;

function abrir() {
  const ws = new WebSocket(dir.ws);
  ws.onopen = () => {
    intento = 0;
    $("estado").textContent = "en vivo";
  };
  ws.onmessage = (ev) => {
    const e = analizarEstado(ev.data);
    if (!e) return;
    hist.meter(e.t, e.temp);
    $("temp").textContent = numero(e.temp) + " °C";
    $("traza").setAttribute("points", hist.trazado(400, 100));
    $("led").checked = e.led;
    $("pie").textContent = `RSSI ${e.rssi} dBm · ` +
      `${e.clientes} navegador(es)`;
  };
  ws.onclose = () => {
    const ms = espera(intento++);
    $("estado").textContent = `sin conexión; reintento en ${ms} ms`;
    setTimeout(abrir, ms);
  };
}

$("led").onchange = async (ev) => {
  const r = await fetch(`${dir.api}/led`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: "valor=" + (ev.target.checked ? 1 : 0),
  });
  if (!r.ok) $("estado").textContent = `la placa dijo ${r.status}`;
};

abrir();
