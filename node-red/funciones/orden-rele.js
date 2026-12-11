// Panel: convierte el interruptor (true/false) o el botón («TOGGLE»)
// en la orden MQTT de la placa. La placa sale de la variable de
// entorno PLACA de esta pestaña (propiedades del flujo).
const placa = env.get("PLACA");
if (!/^[0-9a-f]{6}$/.test(placa || "")) {
    node.error(`PLACA no definida o mal escrita: ${placa}`, msg);
    return null;
}
let orden;
if (msg.payload === true) orden = "ON";
else if (msg.payload === false) orden = "OFF";
else if (msg.payload === "TOGGLE") orden = "TOGGLE";
else return null;
// La misma orden, guardada para las placas que preguntan por HTTP
// (63a). Contexto global (lo ven todas las pestañas) en el almacén
// «file» de settings.js: sobrevive a un reinicio de Node-RED.
const ordenes = global.get("ordenes", "file") || {};
if (orden === "TOGGLE") {
    ordenes[placa] = ordenes[placa] === "ON" ? "OFF" : "ON";
} else {
    ordenes[placa] = orden;
}
global.set("ordenes", ordenes, "file");
return { topic: `libro/${placa}/rele/set`, payload: orden };
