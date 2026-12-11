// Panel MQTT en el navegador: une el formulario, la conexión y las
// tarjetas. La lógica está en placas.js y conexion.js.
import { aplicarMensaje, comprobarUrl } from "./placas.js";
import { conectar } from "./conexion.js";
import { pintar, refrescar } from "./vista.js";

const $ = (id) => document.getElementById(id);
const placas = new Map();
let enlace = null;

// La URL y el usuario se recuerdan; la clave, nunca.
function recordar(cfg) {
  try {
    localStorage.setItem("panel", JSON.stringify({
      url: cfg.url, usuario: cfg.usuario }));
  } catch { /* modo privado: no pasa nada */ }
}
try {
  const r = JSON.parse(localStorage.getItem("panel") ?? "{}");
  if (r.url) $("url").value = r.url;
  if (r.usuario) $("usuario").value = r.usuario;
} catch { /* sin datos guardados */ }

const ordenar = (id, v) => enlace?.ordenar(id, v);

$("formulario").addEventListener("submit", (ev) => {
  ev.preventDefault();
  const cfg = { url: $("url").value.trim(),
                usuario: $("usuario").value.trim(),
                clave: $("clave").value };
  const fallo = comprobarUrl(cfg.url, location.protocol);
  if (fallo) { $("estado").textContent = fallo; return; }
  enlace?.cerrar();
  recordar(cfg);
  $("estado").textContent = "conectando…";
  enlace = conectar(window.mqtt, cfg, {
    conectado: () => { $("estado").textContent = "conectado"; },
    estado: (e) => { $("estado").textContent = e; },
    error: (e) => { $("estado").textContent = "error: " + e.message; },
    mensaje: (tema, texto) => {
      const id = aplicarMensaje(placas, tema, texto, Date.now());
      if (id) pintar($("placas"), placas, id, Date.now(), ordenar);
    },
  });
});

// Cada segundo, el «hace N s»: así se ve si una placa calla.
setInterval(() => refrescar($("placas"), placas, Date.now(),
                            ordenar), 1000);
