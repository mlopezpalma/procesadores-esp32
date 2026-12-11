// Estado del panel MQTT: qué placas hay y qué dijo cada una.
// Funciones puras, sin MQTT ni DOM: se prueban con node --test.
// Temas (los mismos de los proyectos 42a, 42b y 59b):
//   libro/<id>/estado       online | offline (retenido, last will)
//   libro/<id>/temperatura  {"temp":23.4,"n":7,"rssi":-61}
//   libro/<id>/rele         ON | OFF (retenido)
//   libro/<id>/info         {"ip":…,"version":…} (retenido)
//   libro/<id>/rele/set     ON | OFF | TOGGLE (orden de la página)
import { Historial } from "../comun/historial.js";

export const PREFIJO = "libro";
export const SUSCRIPCIONES = ["estado", "temperatura", "rele", "info"]
  .map((que) => `${PREFIJO}/+/${que}`);

// «libro/a1b2c3/temperatura» → {placa: "a1b2c3", que: "temperatura"}
export function analizarTema(tema) {
  const p = tema.split("/");
  if (p.length !== 3 || p[0] !== PREFIJO || p[1] === "") return null;
  return { placa: p[1], que: p[2] };
}

export function temaOrden(placa, que = "rele") {
  if (!/^[\w-]+$/.test(placa)) throw new Error("placa no válida");
  return `${PREFIJO}/${placa}/${que}/set`;
}

function nueva() {
  return { estado: "?", temp: null, rele: null, info: {},
           visto: 0, n: null, perdidos: 0,
           historial: new Historial(120) };
}

// Aplica un mensaje al mapa de placas. Devuelve el id de la placa
// que cambió, o null si el mensaje no es para el panel.
export function aplicarMensaje(placas, tema, texto, ahora) {
  const t = analizarTema(tema);
  if (!t) return null;
  const p = placas.get(t.placa) ?? nueva();
  if (t.que === "estado") {
    p.estado = texto === "online" ? "online" : "offline";
  } else if (t.que === "rele") {
    p.rele = texto.toUpperCase() === "ON";
  } else if (t.que === "info") {
    try { p.info = JSON.parse(texto); } catch { p.info = {}; }
  } else if (t.que === "temperatura") {
    let m;
    try { m = JSON.parse(texto); } catch { return null; }
    const v = Number(m.temp);
    if (!Number.isFinite(v)) return null;
    if (Number.isInteger(m.n) && Number.isInteger(p.n) &&
        m.n > p.n + 1) {
      p.perdidos += m.n - p.n - 1;   // huecos en la secuencia
    }
    if (Number.isInteger(m.n)) p.n = m.n;
    p.temp = v;
    p.historial.meter(ahora, v);
  } else {
    return null;
  }
  p.visto = ahora;
  placas.set(t.placa, p);
  return t.placa;
}

// ¿Se puede usar esta URL de broker desde esta página?
export function comprobarUrl(url, protocoloPagina) {
  let u;
  try { u = new URL(url); } catch {
    return "La URL no es válida.";
  }
  if (u.protocol !== "ws:" && u.protocol !== "wss:") {
    return "El navegador solo habla MQTT por ws:// o wss://.";
  }
  if (protocoloPagina === "https:" && u.protocol === "ws:") {
    return "Una página https:// solo puede abrir wss://.";
  }
  return null;                       // null: todo correcto
}
