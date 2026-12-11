// Panel del registrador (capítulo 77): una tarjeta por nodo con su
// estado, su último evento y su batería. MQTT.js por WebSocket como en
// el capítulo 59; la lógica está en registrador.js.
import { SUSCRIPCION, bateria, nuevoEstado, ordenados, procesar }
  from "./registrador.js";

const est = nuevoEstado();
const $ = (id) => document.getElementById(id);
const TEXTO = { normal: "normal", anomalia: "ANOMALÍA",
                sin_noticias: "sin noticias" };

function pintar() {
  $("pasarela").textContent = `pasarela: ${est.pasarela}`;
  $("nodos").replaceChildren(...ordenados(est).map((n) => {
    const t = document.createElement("section");
    t.className = "tarjeta" + (n.estado === "normal" ? "" : " caida");
    const u = n.ultimo ?? {};
    t.innerHTML = `<h2></h2><p class="grande"></p><p class="pie"></p>`;
    t.querySelector("h2").textContent = `Nodo ${n.id}`;
    t.querySelector(".grande").textContent = TEXTO[n.estado];
    t.querySelector(".pie").textContent = n.ultimo
      ? `último: ${u.clase} (error ${u.error}, ${u.rms_mg} mg) · ` +
        `batería ${bateria(u.bat_mv)} · RSSI ${u.rssi} dBm · ` +
        `perdidos ${u.perdidos} · ` +
        `${n.cuenta.anomalia} anomalías, ${n.cuenta.latido} latidos`
      : "aún sin eventos en esta sesión";
    return t;
  }));
}

$("formulario").onsubmit = (ev) => {
  ev.preventDefault();
  const c = mqtt.connect($("url").value, {
    username: $("usuario").value || undefined,
    password: $("clave").value || undefined,
    reconnectPeriod: 2000,
  });
  c.on("connect", () => {
    $("estado").textContent = "conectado";
    c.subscribe(SUSCRIPCION, { qos: 1 });
  });
  c.on("close", () => $("estado").textContent = "desconectado");
  c.on("message", (tema, carga) => {
    if (procesar(est, tema, carga.toString())) pintar();
  });
};
