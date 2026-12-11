// Simulacro de 'zigbee-herdsman-converters/lib/modernExtend': cada función devuelve
// su nombre y sus argumentos, para que la prueba compruebe lo que pide el converter.
const apunta = (nombre) => (...args) => ({extend: nombre, args});
export const deviceAddCustomCluster = apunta('deviceAddCustomCluster');
export const numeric = apunta('numeric');
export const binary = apunta('binary');
export const enumLookup = apunta('enumLookup');
