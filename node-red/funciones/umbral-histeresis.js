// Aviso con histéresis, una alarma por placa: salta al pasar de
// ALTO y no se rearma hasta bajar de BAJO. ALTO y BAJO son
// propiedades del subflujo (variables de entorno de cada copia).
const alto = Number(env.get("ALTO"));
const bajo = Number(env.get("BAJO"));
if (!(bajo < alto)) {
    node.error(`umbrales mal puestos: BAJO=${bajo} ALTO=${alto}`);
    return null;
}
const placa = msg.topic.split("/")[1] || msg.topic;
const t = msg.payload && msg.payload.temp;
if (!Number.isFinite(t)) return null;
const activas = context.get("activas") || {};
let texto = null;
if (!activas[placa] && t > alto) {
    activas[placa] = true;
    texto = `ALERTA ${placa}: ${t} °C, por encima de ${alto} °C`;
} else if (activas[placa] && t < bajo) {
    activas[placa] = false;
    texto = `FIN ${placa}: ${t} °C, ya por debajo de ${bajo} °C`;
}
context.set("activas", activas);
if (texto === null) return null;   // sin cambio: no se avisa
return { topic: `Aviso de ${placa}`, payload: texto, placa: placa };
