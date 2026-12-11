// InfluxDB: cada medida de «libro/<id>/temperatura» como un punto
// de la medida «temperatura» con la etiqueta placa: lo mismo que
// escribe Telegraf en Series temporales. El nodo de InfluxDB escribe
// todo número de JavaScript como real, igual que Telegraf, así que
// los dos caminos no chocan por el tipo de un campo.
const placa = msg.topic.split("/")[1];
const d = msg.payload;
if (!placa || !Number.isFinite(d && d.temp)) return null;
const campos = { temp: d.temp };
if (Number.isFinite(d.n)) campos.n = d.n;
if (Number.isFinite(d.rssi)) campos.rssi = d.rssi;
msg.payload = {
    measurement: "temperatura",
    tags: { placa: placa },
    fields: campos,
    timestamp: new Date(),          // la hora a la que llegó
};
return msg;
