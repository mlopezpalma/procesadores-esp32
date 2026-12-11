// SQLite: los parámetros de la sentencia preparada del nodo sqlite
// (INSERT … VALUES ($placa, $t, $temp, $rssi)). Con parámetros, un
// texto raro en el tema nunca se convierte en SQL.
const placa = msg.topic.split("/")[1];
const d = msg.payload;
if (!placa || !Number.isFinite(d && d.temp)) return null;
msg.params = {
    $placa: placa,
    $t: Math.round(Date.now() / 1000),     // segundos UTC
    $temp: d.temp,
    $rssi: Number.isFinite(d.rssi) ? d.rssi : null,
};
return msg;
