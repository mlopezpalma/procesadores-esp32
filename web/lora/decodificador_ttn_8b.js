// Capítulo 51, solución del ejercicio 13: decodificador de 8 bytes.
// int16 temperatura (centésimas de °C), uint16 batería (mV), uint8
// contador, uint8 humedad (medios por ciento, 0–200) y uint16 presión
// en décimas de hPa. Todo en big endian, como el de 5 bytes.
function decodeUplink(input) {
  var b = input.bytes;
  if (b.length !== 8) {
    return { errors: ["se esperaban 8 bytes y llegan " + b.length] };
  }
  if (b[5] > 200) {
    return { errors: ["humedad fuera de rango"] };
  }
  var t = (b[0] << 8) | b[1];
  if (t & 0x8000) t -= 0x10000;          // extiende el signo del int16
  return {
    data: {
      temperatura_c: t / 100,
      bateria_v: ((b[2] << 8) | b[3]) / 1000,
      contador: b[4],
      humedad_pct: b[5] / 2,
      presion_hpa: ((b[6] << 8) | b[7]) / 10
    }
  };
}

// Para probarlo con Node.js fuera de la consola de TTN
if (typeof module !== "undefined") {
  module.exports = { decodeUplink: decodeUplink };
}
