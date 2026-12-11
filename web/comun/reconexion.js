// Espera antes del reintento n.º «intento» (0, 1, 2…): crece al
// doble cada vez, hasta un tope, y se le suma azar para que cien
// páginas no reintenten todas en el mismo milisegundo.

export function espera(intento, base = 1000, tope = 30000,
                       azar = Math.random) {
  const exp = Math.min(tope, base * 2 ** Math.max(0, intento));
  return Math.round(exp * (0.5 + azar() / 2));   // entre 50 y 100 %
}
