// Gancho de resolución de módulos de Node: sustituye las bibliotecas de Z2M por los simulacros.
const MAPA = {
    'zigbee-herdsman': new URL('./zigbee-herdsman.mjs', import.meta.url).href,
    'zigbee-herdsman-converters/lib/modernExtend': new URL('./modernExtend.mjs', import.meta.url).href,
};
export async function resolve(especificador, contexto, siguiente) {
    if (MAPA[especificador]) return {url: MAPA[especificador], shortCircuit: true};
    return siguiente(especificador, contexto);
}
