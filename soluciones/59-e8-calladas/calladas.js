// Ejercicio 59.8: qué placas llevan más de «limite» ms sin hablar.
// Función pura: recibe el mapa del panel y la hora, y se prueba con
// node sin navegador. La vista la llamaría en el refresco de 1 s.
export function calladas(placas, ahora, limite = 60000) {
  const ids = [];
  for (const [id, p] of placas) {
    if (p.estado === "online" && ahora - p.visto > limite) ids.push(id);
  }
  return ids.sort();
}
