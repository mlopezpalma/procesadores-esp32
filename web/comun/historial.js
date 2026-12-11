// Últimas N muestras de una magnitud y su trazado en SVG.
// Un búfer circular: al llenarse, la muestra nueva pisa la más
// vieja, así que la memoria no crece aunque la página pase días
// abierta.

export class Historial {
  constructor(capacidad = 120) {
    this.cap = capacidad;
    this.datos = [];          // [t_ms, valor], el más viejo primero
  }

  meter(t, v) {
    if (!Number.isFinite(v)) return;      // NaN o null: no se pinta
    this.datos.push([t, v]);
    if (this.datos.length > this.cap) this.datos.shift();
  }

  ultimo() {
    const n = this.datos.length;
    return n ? this.datos[n - 1][1] : null;
  }

  // Atributo «points» de un <polyline> de ancho × alto píxeles.
  // El eje x es el tiempo y el y se ajusta al mínimo y al máximo.
  trazado(ancho, alto, margen = 2) {
    const n = this.datos.length;
    if (n === 0) return "";
    const ts = this.datos.map((d) => d[0]);
    const vs = this.datos.map((d) => d[1]);
    const t0 = Math.min(...ts), t1 = Math.max(...ts);
    const v0 = Math.min(...vs), v1 = Math.max(...vs);
    const x = (t) => t1 === t0 ? ancho / 2
      : margen + (t - t0) / (t1 - t0) * (ancho - 2 * margen);
    const y = (v) => v1 === v0 ? alto / 2
      : alto - margen - (v - v0) / (v1 - v0) * (alto - 2 * margen);
    return this.datos
      .map(([t, v]) => `${x(t).toFixed(1)},${y(v).toFixed(1)}`)
      .join(" ");
  }
}
