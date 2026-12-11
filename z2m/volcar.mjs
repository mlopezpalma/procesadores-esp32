// Carga un converter con los simulacros y escribe en JSON lo que exporta.
// Uso: node volcar.mjs libro_contador.mjs
import {register} from 'node:module';
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';

register('./simulacros/cargador.mjs', import.meta.url);
const ruta = pathToFileURL(resolve(process.argv[2])).href;
const definicion = (await import(ruta)).default;
console.log(JSON.stringify(definicion));
