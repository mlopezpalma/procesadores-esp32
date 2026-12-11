// Geovalla y rutas del mapa del rastreador 78a: funciones puras, las
// mismas cuentas que python/rastreador/geovalla.py (equirectangular).
export const R_TIERRA = 6371000;
const RAD = Math.PI / 180;

// (x este, y norte) en metros respecto a (lat0, lon0)
export function local(lat0, lon0, lat, lon) {
  return [R_TIERRA * (lon - lon0) * RAD * Math.cos(lat0 * RAD),
          R_TIERRA * (lat - lat0) * RAD];
}

export function distancia(lat0, lon0, lat, lon) {
  const [x, y] = local(lat0, lon0, lat, lon);
  return Math.hypot(x, y);
}

// Cruce de rayos: vertices = [[lat, lon], …] sin repetir el primero
export function dentroPoligono(vertices, lat, lon) {
  const [lat0, lon0] = vertices[0];
  const [px, py] = local(lat0, lon0, lat, lon);
  const p = vertices.map(([a, b]) => local(lat0, lon0, a, b));
  let dentro = false;
  for (let i = 0, j = p.length - 1; i < p.length; j = i++) {
    const [x1, y1] = p[j], [x2, y2] = p[i];
    if ((y1 > py) !== (y2 > py) &&
        px < x1 + ((py - y1) * (x2 - x1)) / (y2 - y1)) dentro = !dentro;
  }
  return dentro;
}

// Rutas por dispositivo a partir de «rastreador/<dev>/posicion»
export class Rutas {
  constructor(maximo = 2000) { this.puntos = new Map(); this.maximo = maximo; }
  meter(tema, texto) {
    const partes = tema.split("/");
    if (partes.length !== 3 || partes[0] !== "rastreador" ||
        partes[2] !== "posicion") return null;
    const p = JSON.parse(texto);
    if (p.fijo === false) return null;
    const ruta = this.puntos.get(partes[1]) ?? [];
    ruta.push([p.lat, p.lon]);
    if (ruta.length > this.maximo) ruta.shift();
    this.puntos.set(partes[1], ruta);
    return { dev: partes[1], p };
  }
}
