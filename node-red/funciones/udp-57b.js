// UDP: el JSON que difunde el 57b al puerto 4210,
// {"id":"a1b2c3","t_ms":12345,"temp":21.53,"led":0}.
// Descarta lo repetido o desordenado con t_ms, como
// python/esp32pc/udp.py, y lo pasa a los navegadores.
let d;
try {
    d = JSON.parse(msg.payload);    // el nodo udp in entrega texto
} catch (e) {
    node.warn("datagrama que no es JSON");
    return null;
}
if (typeof d.id !== "string" || !Number.isFinite(d.temp)) {
    return null;
}
const ultimos = context.get("ultimos") || {};
if (d.id in ultimos && d.t_ms <= ultimos[d.id]) {
    const n = (context.get("desordenados") || 0) + 1;
    context.set("desordenados", n);
    node.status({ text: `${n} desordenados` });
    return null;                    // viejo o repetido
}
ultimos[d.id] = d.t_ms;
context.set("ultimos", ultimos);
msg.topic = d.id;
msg.payload = { id: d.id, temp: d.temp, led: d.led === 1,
                t: Date.now(), origen: "udp" };
return msg;
