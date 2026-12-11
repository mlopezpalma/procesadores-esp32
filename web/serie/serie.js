// Web Serial: abre el puerto de la placa, lee líneas y manda
// órdenes. Solo Chrome, Edge y Opera de escritorio (y Firefox
// reciente); exige https:// o http://localhost y un clic.
import { SeparadorLineas } from "../comun/lineas.js";
import { Historial } from "../comun/historial.js";
import { numero } from "../comun/formato.js";
import { analizar, ordenLed, ordenPeriodo, FILTROS_USB }
  from "./protocolo.js";

const $ = (id) => document.getElementById(id);
const hist = new Historial(200);
let puerto = null, escritor = null, lector = null;

async function enviar(texto) {
  if (!escritor) return;
  await escritor.write(new TextEncoder().encode(texto));
}

function tratar(linea) {
  const m = analizar(linea);
  if (m.tipo === "medida") {
    hist.meter(m.t, m.mv);
    $("mv").textContent = numero(m.mv / 1000, 3) + " V";
    $("traza").setAttribute("points", hist.trazado(400, 100));
    $("led").checked = m.led;
  } else if (m.tipo === "info") {
    $("info").textContent = `${m.chip} · periodo ${m.periodo} ms`;
  } else {
    $("registro").textContent = (linea + "\n" +
      $("registro").textContent).slice(0, 2000);
  }
}

async function leer() {
  const sep = new SeparadorLineas();
  const dec = new TextDecoder();
  lector = puerto.readable.getReader();
  try {
    for (;;) {
      const { value, done } = await lector.read();
      if (done) break;
      for (const l of sep.meter(dec.decode(value, { stream: true }))) {
        tratar(l);
      }
    }
  } finally {
    lector.releaseLock();
  }
}

async function abrir() {
  if (!("serial" in navigator)) {
    $("estado").textContent = "Este navegador no tiene Web Serial.";
    return;
  }
  puerto = await navigator.serial.requestPort({ filters: FILTROS_USB });
  await puerto.open({ baudRate: 115200 });
  escritor = puerto.writable.getWriter();
  $("estado").textContent = "Puerto abierto.";
  await enviar("INFO\n");
  leer().catch((e) => { $("estado").textContent = e.message; });
}

async function cerrar() {
  await lector?.cancel();          // termina el bucle de leer()
  escritor?.releaseLock();
  await puerto?.close();
  puerto = escritor = lector = null;
  $("estado").textContent = "Puerto cerrado.";
}

$("abrir").onclick = () => abrir().catch((e) => {
  $("estado").textContent = e.message;
});
$("cerrar").onclick = () => cerrar();
$("led").onchange = (e) => enviar(ordenLed(e.target.checked));
$("periodo").onchange = (e) => {
  try { enviar(ordenPeriodo(e.target.value)); }
  catch (err) { $("estado").textContent = err.message; }
};
// Si desenchufas la placa, el navegador lo avisa.
navigator.serial?.addEventListener("disconnect", () => {
  $("estado").textContent = "Placa desconectada.";
});
