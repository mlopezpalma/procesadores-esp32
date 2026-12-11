// Meshtastic → Home Assistant. Lee el JSON que deja la pasarela del
// capítulo 52 en «malla/<!nodo>/<puerto>».
// Salida 1: un texto de la malla, como notificación en Home
//           Assistant (acción persistent_notification.create).
// Salida 2: la batería del nodo como sensor MQTT: descubrimiento
//           retenido la primera vez y luego el estado.
const [, nodo, puerto] = msg.topic.split("/");
const d = msg.payload;
if (puerto === "TEXT_MESSAGE_APP" && typeof d.texto === "string") {
    return [{ payload: { title: `Meshtastic ${nodo}`,
                         message: d.texto } }, null];
}
if (puerto !== "TELEMETRY_APP" || !Number.isFinite(d.bateria_pct)) {
    return null;
}
const uid = "malla_" + nodo.replace("!", "");
const estado = `malla/${nodo}/bateria`;
const salida = [{ topic: estado, payload: String(d.bateria_pct) }];
const vistos = context.get("vistos") || {};
if (!vistos[uid]) {
    vistos[uid] = true;
    context.set("vistos", vistos);
    salida.unshift({ topic: `homeassistant/device/${uid}_bat/config`,
        retain: true,
        payload: { device: { identifiers: [uid] },   // mismo aparato
            origin: { name: "libro-esp32-nodered" },
            components: { bat: { platform: "sensor",
                unique_id: `${uid}_bat`, name: "Batería",
                device_class: "battery", unit_of_measurement: "%",
                state_topic: estado } } } });
}
return [null, salida];
