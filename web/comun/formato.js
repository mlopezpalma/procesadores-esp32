// Números y horas como se escriben en España: coma decimal.

export function numero(v, decimales = 1) {
  if (v === null || v === undefined || !Number.isFinite(v)) {
    return "—";
  }
  return v.toFixed(decimales).replace(".", ",");
}

// Hora local hh:mm:ss de una marca en milisegundos.
export function hora(ms) {
  const d = new Date(ms);
  const dos = (n) => String(n).padStart(2, "0");
  return `${dos(d.getHours())}:${dos(d.getMinutes())}:` +
         dos(d.getSeconds());
}

// «hace 5 s», «hace 3 min»: cuánto hace que habló una placa.
export function hace(msAntes, ahora) {
  const s = Math.max(0, Math.round((ahora - msAntes) / 1000));
  if (s < 60) return `hace ${s} s`;
  if (s < 3600) return `hace ${Math.floor(s / 60)} min`;
  return `hace ${Math.floor(s / 3600)} h`;
}
