// API para el ESP32 (63a): POST /api/medida con el cuerpo
// {"placa":"a1b2c3","temp":21.5,"n":17,"rssi":-61}.
// Salida 1: la respuesta HTTP (204, o 400 con el motivo).
// Salida 2: la medida, publicada en MQTT como la del 59b.
const m = msg.payload;              // http in ya analizó el JSON
const fallo = (motivo) => {
    msg.statusCode = 400;
    msg.payload = { error: motivo };
    return [msg, null];
};
if (m === null || typeof m !== "object") return fallo("no es JSON");
if (!/^[0-9a-f]{6}$/.test(m.placa)) return fallo("placa");
if (!Number.isFinite(m.temp) || m.temp < -40 || m.temp > 125) {
    return fallo("temp fuera de -40…125 °C");
}
if (!Number.isInteger(m.n) || m.n < 0) return fallo("n");
const rssi = Number.isInteger(m.rssi) ? m.rssi : null;
const aMqtt = {
    topic: `libro/${m.placa}/temperatura`,
    payload: { temp: m.temp, n: m.n, rssi: rssi },
};
msg.statusCode = 204;               // aceptado, sin cuerpo
msg.payload = "";
return [msg, aMqtt];
