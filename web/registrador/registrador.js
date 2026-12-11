// Lógica del panel del registrador (capítulo 77), sin DOM: se prueba
// con node --test (web/pruebas/registrador.test.js). Los temas son
// los que publica la pasarela 77b (pasarela.h y pasarela.py).
export const BASE = "libro/registrador/";
export const SUSCRIPCION = BASE + "#";
export const ESTADOS = ["normal", "anomalia", "sin_noticias"];

export function nuevoEstado() {
  return { pasarela: "?", nodos: {} };
}

// Aplica un mensaje; devuelve el nodo cambiado, «pasarela» o null.
export function procesar(est, tema, texto, ahora = Date.now()) {
  if (!tema.startsWith(BASE)) return null;
  const [id, sub] = tema.slice(BASE.length).split("/");
  if (id === "pasarela" && sub === "disponible") {
    est.pasarela = texto;
    return "pasarela";
  }
  if (!/^[0-9a-f]{12}$/.test(id)) return null;
  const n = (est.nodos[id] ??= {
    id, estado: "normal", ultimo: null, visto: null,
    cuenta: { latido: 0, anomalia: 0, normal: 0 },
  });
  if (sub === "estado") {
    if (!ESTADOS.includes(texto)) return null;
    n.estado = texto;
  } else if (sub === "evento") {
    const e = JSON.parse(texto);
    if (!(e.clase in n.cuenta)) return null;
    n.cuenta[e.clase] += 1;
    n.ultimo = e;
    n.visto = ahora;
  } else return null;
  return id;
}

// Volts con coma decimal: 3912 mV → «3,91 V»; 0 → «sin medir».
export function bateria(mv) {
  return mv ? (mv / 1000).toFixed(2).replace(".", ",") + " V"
            : "sin medir";
}

// Nodos ordenados: primero los que tienen anomalía, después los que
// callan y al final los normales; dentro, por identificador.
export function ordenados(est) {
  const peso = { anomalia: 0, sin_noticias: 1, normal: 2 };
  return Object.values(est.nodos).sort((a, b) =>
    peso[a.estado] - peso[b.estado] || a.id.localeCompare(b.id));
}
