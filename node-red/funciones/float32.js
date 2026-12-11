// Dos registros de 16 bits → un real IEEE 754 de 32 bits. ORDEN es
// una propiedad del subflujo: «ABCD» si la palabra alta va primero
// (SDM120, Modbus RTU) y «CDAB» si va al revés (otros equipos).
const [r0, r1] = msg.payload;
const alta = env.get("ORDEN") === "CDAB" ? r1 : r0;
const baja = env.get("ORDEN") === "CDAB" ? r0 : r1;
const b = Buffer.alloc(4);
b.writeUInt16BE(alta, 0);
b.writeUInt16BE(baja, 2);
msg.payload = b.readFloatBE(0);
return msg;
