// Ejercicio 59.7: el panel entiende también libro/<id>/humedad.
// Envuelve aplicarMensaje() de web/panel-mqtt/placas.js: la humedad
// se trata aquí y todo lo demás sigue igual.
import { aplicarMensaje as original, PREFIJO, SUSCRIPCIONES }
  from "../../web/panel-mqtt/placas.js";

export const SUSCRIPCIONES_H = [...SUSCRIPCIONES,
                                `${PREFIJO}/+/humedad`];

export function aplicarMensaje(placas, tema, texto, ahora) {
  const p = tema.split("/");
  if (p.length === 3 && p[0] === PREFIJO && p[2] === "humedad") {
    let m;
    try { m = JSON.parse(texto); } catch { return null; }
    const v = Number(m.hum);
    if (!Number.isFinite(v) || v < 0 || v > 100) return null;
    // Si la placa es nueva, se crea con un estado y se deja en «?».
    const nueva = !placas.has(p[1]);
    const temaEstado = `${PREFIJO}/${p[1]}/estado`;
    if (nueva) original(placas, temaEstado, "?", ahora);
    const placa = placas.get(p[1]);
    if (nueva) placa.estado = "?";
    placa.hum = v;
    placa.visto = ahora;
    return p[1];
  }
  return original(placas, tema, texto, ahora);
}
