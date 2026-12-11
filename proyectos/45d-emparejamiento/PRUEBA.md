# PRUEBA — 45d-emparejamiento

## Material
- Placa con BLE y un móvil con nRF Connect.

## Conexiones
| Elemento | Conexión |
|---|---|
| Placa | solo USB |

## Pasos
1. Graba y abre el monitor.
2. Conecta desde nRF Connect y lee la característica `…0012`.
3. Teclea en el móvil el número que aparece en el monitor.
4. Desconecta y vuelve a conectar: lee otra vez.
5. Escribe `x` en el monitor, borra el vínculo también en el móvil y repite.

## Debe verse
- La primera lectura pide emparejar; el monitor muestra `>>> Teclea en el móvil: NNNNNN <<<`.
- `Seguridad: cifrado sí, autenticado sí, vinculado sí, clave de 16 bytes`; la lectura devuelve `Solo con passkey`.
- Al reconectar no pide número (vínculo guardado) y `b` cuenta 1.
- Con un número equivocado, el emparejamiento falla y la lectura no llega.
