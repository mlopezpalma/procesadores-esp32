// Mapa en vivo del rastreador 78a: Leaflet con las teselas de
// OpenStreetMap y MQTT.js por WebSocket. Dibuja la ruta de cada nodo,
// su última posición y la geovalla, y avisa de las alarmas.
import { Rutas } from "./geovalla.js";

const $ = (id) => document.getElementById(id);
const mapa = L.map("mapa").setView([41.387, 2.17], 15);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 19, attribution: "© OpenStreetMap" }).addTo(mapa);
const rutas = new Rutas(), capas = new Map();
let valla = null;

function dibujar(dev, p) {
  const ruta = rutas.puntos.get(dev);
  let c = capas.get(dev);
  if (!c) {
    c = { linea: L.polyline(ruta).addTo(mapa),
          marca: L.circleMarker(ruta.at(-1), { radius: 6 }).addTo(mapa) };
    capas.set(dev, c);
    mapa.setView(ruta.at(-1));
  }
  c.linea.setLatLngs(ruta);
  c.marca.setLatLng(ruta.at(-1)).bindTooltip(
    `${dev}: ${p.vel_kmh ?? "?"} km/h, batería ${p.bateria_v ?? "?"} V`);
}

function conectar() {
  const cli = mqtt.connect($("broker").value);
  cli.on("connect", () => {
    $("estado").textContent = "Conectado.";
    cli.subscribe("rastreador/+/#", { qos: 1 });
  });
  cli.on("message", (tema, carga) => {
    if (tema.endsWith("/alarma")) {
      const a = JSON.parse(carga.toString());
      $("alarmas").prepend(Object.assign(document.createElement("li"), {
        textContent: `${tema.split("/")[1]}: ${a.evento} de la valla` }));
      return;
    }
    const r = rutas.meter(tema, carga.toString());
    if (r) dibujar(r.dev, r.p);
  });
}

$("conectar").addEventListener("click", conectar);
$("valla").addEventListener("change", () => {
  const [la, lo, ra] = $("valla").value.split(",").map(Number);
  if (valla) valla.remove();
  valla = L.circle([la, lo], { radius: ra, fill: false }).addTo(mapa);
});
