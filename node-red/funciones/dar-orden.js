// API para el ESP32 (63a): GET /api/orden/<placa> devuelve «ON» u
// «OFF», la última orden del panel para esa placa. msg.req.params
// trae lo que casa con «:placa» en la URL del nodo http in.
const placa = msg.req.params.placa;
const ordenes = global.get("ordenes", "file") || {};
msg.headers = { "Content-Type": "text/plain" };
if (Object.prototype.hasOwnProperty.call(ordenes, placa)) {
    msg.statusCode = 200;
    msg.payload = ordenes[placa];
} else {
    msg.statusCode = 404;           // aún no hay orden para ella
    msg.payload = "";
}
return msg;
