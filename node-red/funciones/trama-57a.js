// Serie: tramas del 57a, 0x7E | largo | sec | datos | CRC-16.
// El nodo serial entrega trozos de bytes que no respetan las
// tramas: se juntan en el contexto del nodo y se sacan las
// completas con el CRC bueno, igual que tramas.Desentramador.
const INICIO = 0x7e, MAX_DATOS = 32, T_MEDIDA = 0x01;
function crc16(bytes) {             // CRC-16/CCITT-FALSE
    let crc = 0xffff;
    for (const b of bytes) {
        crc ^= b << 8;
        for (let i = 0; i < 8; i++) {
            crc = crc & 0x8000 ? (crc << 1) ^ 0x1021 : crc << 1;
            crc &= 0xffff;
        }
    }
    return crc;
}
let buf = Buffer.concat([context.get("buf") || Buffer.alloc(0),
                         msg.payload]);
const salida = [];
for (;;) {
    const i = buf.indexOf(INICIO);
    if (i < 0) { buf = Buffer.alloc(0); break; }
    buf = buf.subarray(i);                 // basura antes del inicio
    if (buf.length < 2) break;
    const largo = buf[1];
    if (largo > MAX_DATOS) { buf = buf.subarray(1); continue; }
    if (buf.length < largo + 5) break;     // falta el resto
    const cuerpo = buf.subarray(1, largo + 3);
    if (crc16(cuerpo) !== buf.readUInt16BE(largo + 3)) {
        buf = buf.subarray(1);             // 0x7E falso
        continue;
    }
    const datos = cuerpo.subarray(2);
    if (datos[0] === T_MEDIDA && datos.length === 8) {
        salida.push({ topic: "57a", payload: {
            sec: cuerpo[1],
            t_ms: datos.readUInt32LE(1),
            temp: datos.readInt16LE(5) / 100,     // 0,01 °C
            led: datos[7] === 1 } });
    }
    buf = buf.subarray(largo + 5);
}
context.set("buf", Buffer.from(buf));      // lo que queda, a medias
return [salida];                           // varios mensajes
