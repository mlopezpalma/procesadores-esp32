// Capítulo 51, proyecto 51d: decodificador de la carga útil para la
// consola de The Things Network (Payload formatters → Uplink → Custom
// JavaScript). Formato (big endian): int16 temperatura en centésimas
// de °C, uint16 batería en mV y uint8 contador, como lora/carga.py.
function decodeUplink(input) {
  var b = input.bytes;
  if (b.length !== 5) {
    return { errors: ["se esperaban 5 bytes y llegan " + b.length] };
  }
  var t = (b[0] << 8) | b[1];
  if (t & 0x8000) t -= 0x10000;           // extiende el signo del int16
  var mv = (b[2] << 8) | b[3];
  return {
    data: {
      temperatura_c: t / 100,
      bateria_v: mv / 1000,
      contador: b[4]
    }
  };
}

// Para probarlo con Node.js fuera de la consola de TTN
if (typeof module !== "undefined") {
  module.exports = { decodeUplink: decodeUplink };
}
