// La PWA: el panel MQTT de bolsillo. Reutiliza los módulos del
// panel de escritorio y añade lo propio de una aplicación
// instalada: registrar el service worker y recordar la última
// lectura de cada placa para enseñarla sin red.
import { aplicarMensaje, comprobarUrl } from "../panel-mqtt/placas.js";
import { conectar } from "../panel-mqtt/conexion.js";
import { pintar, refrescar } from "../panel-mqtt/vista.js";

const $ = (id) => document.getElementById(id);
const placas = new Map();
let enlace = null;
const ordenar = (id, v) => enlace?.ordenar(id, v);

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("sw.js")
    .catch((e) => { $("estado").textContent = e.message; });
}

// Lo último que se supo de cada placa, para abrir sin red.
function guardar() {
  const resumen = [...placas].map(([id, p]) => [id, p.temp, p.visto]);
  try { localStorage.setItem("ultimas", JSON.stringify(resumen)); }
  catch { /* sin almacenamiento: no se recuerda */ }
}
try {
  for (const [id, temp, visto] of
       JSON.parse(localStorage.getItem("ultimas") ?? "[]")) {
    const tema = `libro/${id}/temperatura`;
    aplicarMensaje(placas, tema, JSON.stringify({ temp }), visto);
    placas.get(id).estado = "sin datos nuevos";
    pintar($("placas"), placas, id, Date.now(), ordenar);
  }
} catch { /* nada guardado */ }

$("formulario").addEventListener("submit", (ev) => {
  ev.preventDefault();
  const cfg = { url: $("url").value.trim(), usuario:
                $("usuario").value.trim(), clave: $("clave").value };
  const fallo = comprobarUrl(cfg.url, location.protocol);
  if (fallo) { $("estado").textContent = fallo; return; }
  enlace?.cerrar();
  enlace = conectar(window.mqtt, cfg, {
    conectado: () => { $("estado").textContent = "conectado"; },
    estado: (e) => { $("estado").textContent = e; },
    error: (e) => { $("estado").textContent = e.message; },
    mensaje: (tema, texto) => {
      const id = aplicarMensaje(placas, tema, texto, Date.now());
      if (id) {
        pintar($("placas"), placas, id, Date.now(), ordenar);
        guardar();
      }
    },
  });
});

setInterval(() => refrescar($("placas"), placas, Date.now(),
                            ordenar), 1000);
