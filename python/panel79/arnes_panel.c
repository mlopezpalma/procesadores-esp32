/* Arnés de PC para panel_logica.c (proyecto 79a): funciones de
 * acceso a panel_t para usarlas desde Python con ctypes. */
#include "panel_logica.h"

size_t arnes_tamano(void) { return sizeof(panel_t); }
int arnes_n_aparatos(void) { return N_APARATOS; }
int arnes_estado(const panel_t *p, int i) { return p->ap[i].estado; }
int arnes_brillo(const panel_t *p, int i) { return p->ap[i].brillo; }
int arnes_pendiente(const panel_t *p, int i) {
  return p->ap[i].pendiente;
}
int arnes_fallo(const panel_t *p, int i) { return p->ap[i].fallo; }
int arnes_disponible(const panel_t *p, int i) {
  return p->ap[i].disponible;
}
float arnes_valor(const panel_t *p, int j) { return p->se[j].valor; }
int arnes_valido(const panel_t *p, int j) { return p->se[j].valido; }
int arnes_dia(const panel_t *p, int j, int k) { return p->se[j].dia[k]; }
