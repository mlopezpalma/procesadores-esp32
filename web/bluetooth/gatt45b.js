// El servicio GATT del periférico 45b (capítulo de Bluetooth):
// los mismos UUID que su main.cpp y que python/ble/gatt.py. La
// prueba test_web.py comprueba que coinciden.
const RAIZ = "-3478-44b5-bdd8-4504c75dd66f";
export const SERVICIO = "e0e50001" + RAIZ;
export const CAR = {
  temp: "e0e50002" + RAIZ,     // notifica: int16 LE, centésimas °C
  led: "e0e50003" + RAIZ,      // escribe: 1 byte, 0 o 1
  rele: "e0e50004" + RAIZ,     // escribe: 1 byte, 0 o 1
};

// DataView de 2 bytes → °C, o null si la placa dice «sin dato».
export function temperatura(vista) {
  if (vista.byteLength < 2) return null;
  const v = vista.getInt16(0, true);           // little endian
  return v === -32768 ? null : v / 100;
}

export function byteOrden(encendido) {
  return new Uint8Array([encendido ? 1 : 0]);
}
