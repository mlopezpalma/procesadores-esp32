// Solución 63.5: GET /api/placas. Va en la pestaña «Panel», porque
// flow.placas (lo guarda extraer-placa) solo se ve desde ella.
// Devuelve la última medida de cada placa y hace cuánto llegó.
const placas = flow.get("placas") || {};
const ahora = Date.now();
const lista = Object.entries(placas).map(([id, p]) => ({
    placa: id, temp: p.temp, rssi: p.rssi,
    hace_s: Math.round((ahora - p.t) / 1000),
}));
lista.sort((a, b) => a.placa.localeCompare(b.placa));
msg.payload = lista;          // http response lo manda como JSON
msg.statusCode = 200;
return msg;
