// Pasarela Modbus: el objeto que arma el join, {tension, corriente,
// potencia, frecuencia, energia}, se publica igual que el 55d en
// «libro/sdm120/<id>/estado». La primera vez sale también el
// descubrimiento por dispositivo, retenido: el broker lo guarda.
const id = env.get("MEDIDOR_ID") || "sdm120_nodered";
const base = `libro/sdm120/${id}`;
const estado = {};
for (const [clave, v] of Object.entries(msg.payload)) {
    if (Number.isFinite(v)) estado[clave] = Math.round(v * 1000) / 1000;
}
const medida = { topic: `${base}/estado`, payload: estado };
if (context.get("anunciado")) return [medida, null];
context.set("anunciado", true);
const UNIDADES = { tension: ["V", "voltage"],
    corriente: ["A", "current"], potencia: ["W", "power"],
    frecuencia: ["Hz", "frequency"], energia: ["kWh", "energy"] };
const comps = {};
for (const [clave, [unidad, clase]] of Object.entries(UNIDADES)) {
    comps[clave] = { platform: "sensor", unique_id: `${id}_${clave}`,
        name: clave, device_class: clase,
        unit_of_measurement: unidad,
        state_class: clave === "energia" ? "total_increasing"
                                         : "measurement",
        state_topic: `${base}/estado`,
        value_template: `{{ value_json.${clave} }}` };
}
const config = {
    topic: `homeassistant/device/${id}/config`, retain: true,
    payload: { device: { identifiers: [id], name: "SDM120 (Node-RED)",
                         manufacturer: "Eastron" },
               origin: { name: "libro-esp32-nodered" },
               components: comps } };
return [medida, config];
