// Web Bluetooth con el periférico 45b: conecta, se suscribe a la
// temperatura y, si la conexión se cae, reintenta solo, con una
// espera que crece. Chrome y Edge; Firefox y Safari no la tienen.
import { SERVICIO, CAR, temperatura, byteOrden } from "./gatt45b.js";
import { espera } from "../comun/reconexion.js";
import { Historial } from "../comun/historial.js";
import { numero } from "../comun/formato.js";

const $ = (id) => document.getElementById(id);
const hist = new Historial(300);
let disp = null, car = {}, intento = 0, quiereConexion = false;

function alNotificar(ev) {
  const t = temperatura(ev.target.value);
  $("temp").textContent =
    t === null ? "sin dato" : numero(t, 2) + " °C";
  if (t !== null) {
    hist.meter(Date.now(), t);
    $("traza").setAttribute("points", hist.trazado(400, 100));
  }
}

async function enlazar() {
  const servidor = await disp.gatt.connect();
  const serv = await servidor.getPrimaryService(SERVICIO);
  car = {};
  for (const [k, uuid] of Object.entries(CAR)) {
    car[k] = await serv.getCharacteristic(uuid);
  }
  car.temp.addEventListener("characteristicvaluechanged", alNotificar);
  await car.temp.startNotifications();     // 0x0001 en el CCCD
  intento = 0;
  $("estado").textContent = `Conectado a ${disp.name ?? "45b"}.`;
}

async function alCaer() {
  car = {};
  while (quiereConexion && !disp.gatt.connected) {
    const ms = espera(intento++);
    $("estado").textContent = `Caído; reintento en ${ms} ms.`;
    await new Promise((r) => setTimeout(r, ms));
    try { await enlazar(); } catch { /* sigue intentando */ }
  }
}

$("conectar").onclick = async () => {
  if (!navigator.bluetooth) {
    $("estado").textContent = "Sin Web Bluetooth en este navegador.";
    return;
  }
  try {
    // El navegador enseña su lista; la página no ve otros aparatos.
    disp = await navigator.bluetooth.requestDevice({
      filters: [{ services: [SERVICIO] }] });
    disp.addEventListener("gattserverdisconnected", alCaer);
    quiereConexion = true;
    await enlazar();
  } catch (e) {
    $("estado").textContent = e.message;
  }
};

$("soltar").onclick = () => {
  quiereConexion = false;
  disp?.gatt.disconnect();
};

for (const b of document.querySelectorAll("button[data-car]")) {
  b.onclick = async () => {
    const c = car[b.dataset.car];
    if (!c) { $("estado").textContent = "Conecta primero."; return; }
    await c.writeValueWithResponse(byteOrden(b.dataset.v === "1"));
  };
}
