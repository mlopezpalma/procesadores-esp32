// Dibuja una tarjeta por placa. Todo lo que llega por MQTT se
// escribe con textContent, nunca con innerHTML: un tema con
// «<script>» no debe poder ejecutar nada en la página.
import { numero, hace } from "../comun/formato.js";

const SVG = "http://www.w3.org/2000/svg";
const tarjetas = new Map();          // id → elementos de su tarjeta

function crear(contenedor, id, ordenar) {
  const art = document.createElement("article");
  art.className = "tarjeta";
  const h = document.createElement("h2");
  h.textContent = id;
  const temp = document.createElement("p");
  temp.className = "grande";
  const svg = document.createElementNS(SVG, "svg");
  svg.setAttribute("viewBox", "0 0 240 60");
  const linea = document.createElementNS(SVG, "polyline");
  svg.append(linea);
  const pie = document.createElement("p");
  pie.className = "pie";
  const botones = document.createElement("p");
  for (const v of ["ON", "OFF"]) {
    const b = document.createElement("button");
    b.textContent = "Relé " + v;
    b.onclick = () => ordenar(id, v);
    botones.append(b);
  }
  art.append(h, temp, svg, pie, botones);
  contenedor.append(art);
  const t = { art, temp, linea, pie, botones };
  tarjetas.set(id, t);
  return t;
}

export function pintar(contenedor, placas, id, ahora, ordenar) {
  const p = placas.get(id);
  const t = tarjetas.get(id) ?? crear(contenedor, id, ordenar);
  t.art.classList.toggle("caida", p.estado !== "online");
  t.temp.textContent = numero(p.temp) + " °C";
  t.linea.setAttribute("points", p.historial.trazado(240, 60));
  const rele = p.rele === null ? "?" : p.rele ? "encendido" : "apagado";
  t.pie.textContent = `${p.estado} · relé ${rele} · ` +
    `${hace(p.visto, ahora)}` +
    (p.perdidos ? ` · ${p.perdidos} perdidos` : "") +
    (p.info.version ? ` · v${p.info.version}` : "");
}

// Refresca solo el «hace N s» de todas las tarjetas.
export function refrescar(contenedor, placas, ahora, ordenar) {
  for (const id of placas.keys()) {
    pintar(contenedor, placas, id, ahora, ordenar);
  }
}
