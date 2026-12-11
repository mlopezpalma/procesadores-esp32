// Panel: de «libro/<id>/temperatura» con {"temp","n","rssi"} saca la
// placa y deja en msg.payload solo la temperatura, que es lo que
// esperan el indicador y la gráfica. msg.topic = placa: la gráfica
// dibuja una serie por cada topic distinto.
const partes = msg.topic.split("/");      // libro, id, temperatura
if (partes.length !== 3 || partes[0] !== "libro") {
    return null;                           // no es de una placa
}
const placa = partes[1];
const d = msg.payload;                     // objeto: el nodo MQTT
if (d === null || typeof d !== "object"    // ya analizó el JSON
        || !Number.isFinite(d.temp)) {
    node.warn(`carga no válida de ${placa}: ${JSON.stringify(d)}`);
    return null;
}
// La última medida de cada placa, en el contexto de la pestaña
const vistas = flow.get("placas") || {};
vistas[placa] = { temp: d.temp, rssi: d.rssi, t: Date.now() };
flow.set("placas", vistas);
node.status({ text: `${placa}: ${d.temp} °C` });
msg.placa = placa;
msg.topic = placa;
msg.payload = d.temp;
return msg;
