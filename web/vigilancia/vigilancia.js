// Lógica del panel de cámaras del capítulo 76, sin DOM: se prueba con
// node --test (web/pruebas/vigilancia.test.js). Los temas son los de
// protocolo.h y python/vigilancia/protocolo.py.
export const RAIZ = "libro";
export const SERVICIO = "vigilancia";
export const SUSCRIPCION = `${RAIZ}/+/${SERVICIO}/#`;
export const SUBTEMAS = ["disponible", "estado", "evento", "foto",
                         "orden"];

// «libro/a1b2c3/vigilancia/foto» → {id: "a1b2c3", sub: "foto"}
export function partir(tema) {
  const p = tema.split("/");
  if (p.length !== 4 || p[0] !== RAIZ || p[2] !== SERVICIO) return null;
  return { id: p[1], sub: p[3] };
}

export function temaOrden(id) {
  return `${RAIZ}/${id}/${SERVICIO}/orden`;
}

// Estado de todas las cámaras. «carga» es un Uint8Array (MQTT.js);
// las fotos se guardan como bytes y la vista hace el Blob.
export function nuevoEstado() {
  return { camaras: {} };
}

export function procesar(est, tema, carga, maxEventos = 50) {
  const t = partir(tema);
  if (!t) return null;
  const c = (est.camaras[t.id] ??= {
    id: t.id, disponible: "?", estado: {}, eventos: [], foto: null,
    fotos: 0,
  });
  const texto = () => new TextDecoder().decode(carga);
  if (t.sub === "disponible") c.disponible = texto();
  else if (t.sub === "estado") c.estado = JSON.parse(texto());
  else if (t.sub === "evento") {
    const e = JSON.parse(texto());
    if (e.tipo !== "inicio" && e.tipo !== "fin") return null;
    c.eventos.unshift(e);
    c.eventos.length = Math.min(c.eventos.length, maxEventos);
  } else if (t.sub === "foto") {
    c.foto = carga;
    c.fotos += 1;
  } else return null;
  return t.id;
}

// Una línea de texto por evento, para la lista.
export function describir(e) {
  const hora = e.t ? new Date(e.t * 1000).toLocaleTimeString("es-ES")
                   : "sin hora";
  return e.tipo === "inicio"
    ? `${hora} · evento ${e.evento}: persona (p = ${e.p.toFixed(2)})`
    : `${hora} · evento ${e.evento}: fin, ${e.dur_s} s y ` +
      `${e.fotos} fotos`;
}
