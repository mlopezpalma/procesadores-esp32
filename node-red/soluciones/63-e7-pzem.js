// Solución 63.7: los 10 registros del PZEM-004T v3.0 (función 04
// desde la dirección 0; mapa de Modbus RTU) a un objeto con las
// mismas claves que el SDM120. Los valores de 32 bits llevan la
// palabra baja primero.
const r = msg.payload;
if (!Array.isArray(r) || r.length !== 10) return null;
const u32 = (i) => r[i] + r[i + 1] * 65536;     // baja, alta
msg.payload = {
    tension: r[0] * 0.1,            // décimas de V
    corriente: u32(1) * 0.001,      // mA
    potencia: u32(3) * 0.1,         // décimas de W
    energia: u32(5) / 1000,         // Wh → kWh, como el SDM120
    frecuencia: r[7] * 0.1,         // décimas de Hz
    factor_potencia: r[8] * 0.01,   // centésimas
    alarma: r[9],                   // tal cual, sin interpretar
};
return msg;
