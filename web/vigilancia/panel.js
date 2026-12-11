// Panel de cámaras del capítulo 76: conecta al broker por WebSocket
// con MQTT.js (capítulo 59) y pinta cada cámara con su estado, su
// última foto y sus eventos. La lógica está en vigilancia.js.
import { SUSCRIPCION, describir, nuevoEstado, procesar, temaOrden }
  from "./vigilancia.js";

const est = nuevoEstado();
const $ = (id) => document.getElementById(id);
let cliente = null;

function pintar(id) {
  const c = est.camaras[id];
  let t = document.querySelector(`[data-id="${id}"]`);
  if (!t) {
    t = document.createElement("section");
    t.className = "tarjeta";
    t.dataset.id = id;
    t.innerHTML = `<h2></h2><p class="pie"></p><img alt="última foto"
      width="320"><div><button data-o="armar">Armar</button>
      <button data-o="desarmar">Desarmar</button></div><ol></ol>`;
    t.querySelectorAll("button").forEach((b) => b.onclick = () =>
      cliente?.publish(temaOrden(id), b.dataset.o,
                       { qos: 1, retain: false }));
    $("camaras").append(t);
  }
  const e = c.estado;
  t.classList.toggle("caida", c.disponible !== "online");
  t.querySelector("h2").textContent = `Cámara ${id}`;
  t.querySelector(".pie").textContent = [c.disponible,
    e.armada ? "armada" : "desarmada", e.privada ? "PRIVADA" : "",
    e.persona ? "persona a la vista" : "nadie"].filter(Boolean)
    .join(" · ");
  if (c.foto) {
    const img = t.querySelector("img");
    URL.revokeObjectURL(img.src);          // libera la anterior
    img.src = URL.createObjectURL(new Blob([c.foto],
                                           { type: "image/jpeg" }));
    c.foto = null;
  }
  t.querySelector("ol").replaceChildren(...c.eventos.map((ev) => {
    const li = document.createElement("li");
    li.textContent = describir(ev);
    return li;
  }));
}

$("formulario").onsubmit = (ev) => {
  ev.preventDefault();
  cliente?.end(true);
  cliente = mqtt.connect($("url").value, {
    username: $("usuario").value || undefined,
    password: $("clave").value || undefined,
    reconnectPeriod: 2000,
  });
  cliente.on("connect", () => {
    $("estado").textContent = "conectado";
    cliente.subscribe(SUSCRIPCION, { qos: 1 });
  });
  cliente.on("close", () => $("estado").textContent = "desconectado");
  cliente.on("message", (tema, carga) => {
    const id = procesar(est, tema, carga);
    if (id) pintar(id);
  });
};
