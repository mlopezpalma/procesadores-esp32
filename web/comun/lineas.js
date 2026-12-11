// Separa en líneas un texto que llega a trozos (Web Serial, BLE…).
// Un trozo puede traer media línea o varias: lo que queda sin \n se
// guarda hasta el trozo siguiente. Sin DOM: se prueba con node.

export class SeparadorLineas {
  constructor(maximo = 512) {
    this.resto = "";          // línea a medias
    this.maximo = maximo;     // más larga que esto: es basura
    this.descartadas = 0;
  }

  // Devuelve las líneas completas, sin \r final y sin las vacías.
  meter(trozo) {
    const partes = (this.resto + trozo).split("\n");
    this.resto = partes.pop();
    if (this.resto.length > this.maximo) {
      this.resto = "";
      this.descartadas++;
    }
    const lineas = [];
    for (const p of partes) {
      const l = p.replace(/\r$/, "");
      if (l.length > this.maximo) this.descartadas++;
      else if (l.length > 0) lineas.push(l);
    }
    return lineas;
  }
}
