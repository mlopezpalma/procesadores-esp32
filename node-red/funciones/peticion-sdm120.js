// Pasarela Modbus: tras el split, msg.payload es la dirección de un
// registro del SDM120 y msg.parts.key su nombre. El Flex Getter
// pide 2 registros (un real de 32 bits) con la función 04.
msg.payload = {
    fc: 4,                                 // leer registros de entrada
    unitid: Number(env.get("UNIDAD") || 1),
    address: msg.payload,
    quantity: 2,
};
return msg;
