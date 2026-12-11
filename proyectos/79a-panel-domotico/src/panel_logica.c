/* Lógica del panel (ver panel_logica.h). Sin memoria dinámica: todo
 * vive en panel_t. El JSON de Zigbee2MQTT se lee con un buscador
 * mínimo de claves, que basta para «state», «brightness» y las
 * medidas; no es un analizador JSON general. */
#include "panel_logica.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* Busca "clave" y deja p justo después de los dos puntos. */
static const char *json_valor(const char *j, const char *clave) {
  char patron[40];
  snprintf(patron, sizeof patron, "\"%s\"", clave);
  const char *p = strstr(j, patron);
  if (!p) return NULL;
  p += strlen(patron);
  while (*p == ' ' || *p == '\t') p++;
  if (*p != ':') return NULL;
  p++;
  while (*p == ' ' || *p == '\t') p++;
  return p;
}

static int json_texto(const char *j, const char *clave, char *out,
                      size_t n) {
  const char *p = json_valor(j, clave);
  if (!p || *p != '"') return 0;
  size_t k = 0;
  for (p++; *p && *p != '"' && k + 1 < n; p++) out[k++] = *p;
  out[k] = 0;
  return *p == '"';
}

static int json_numero(const char *j, const char *clave, float *v) {
  const char *p = json_valor(j, clave);
  if (!p) return 0;
  char *fin;
  *v = strtof(p, &fin);
  return fin != p;
}

void panel_iniciar(panel_t *p) {
  memset(p, 0, sizeof *p);
  for (int i = 0; i < N_APARATOS; i++) p->ap[i].disponible = 1;
  for (int j = 0; j < N_SENSORES; j++) {
    p->se[j].paso = -1;
    for (unsigned k = 0; k < HIST_PUNTOS; k++)
      p->se[j].dia[k] = HIST_VACIO;
  }
}

int panel_orden(panel_t *p, int i, int encender, int brillo,
                uint32_t t_ms, char *tema, size_t nt, char *carga,
                size_t nc) {
  if (i < 0 || i >= N_APARATOS) return 0;
  const aparato_cfg_t *c = &APARATOS[i];
  int a, b;
  if (c->tipo == TIPO_LUZ_Z2M) {
    a = snprintf(tema, nt, PREFIJO_Z2M "%s/set", c->tema);
    if (encender && c->regulable && brillo >= 0) {
      if (brillo > 254) brillo = 254;
      b = snprintf(carga, nc, "{\"state\":\"ON\",\"brightness\":%d}",
                   brillo);
    } else {
      b = snprintf(carga, nc, "{\"state\":\"%s\"}",
                   encender ? "ON" : "OFF");
    }
  } else {
    a = snprintf(tema, nt, "%s/set", c->tema);
    b = snprintf(carga, nc, "%s", encender ? "ON" : "OFF");
  }
  if (a < 0 || b < 0 || (size_t)a >= nt || (size_t)b >= nc) return 0;
  p->ap[i].pendiente = 1;
  p->ap[i].t_orden = t_ms;
  return 1;
}

static void confirmar(aparato_t *a, int encendido) {
  a->estado = encendido ? EST_ENCENDIDO : EST_APAGADO;
  a->pendiente = 0;
  a->fallo = 0;
  a->disponible = 1;
}

/* «online»/«offline» en texto (Z2M 1.x, 78b) o en JSON (Z2M 2.x) */
static int es_online(const char *carga) {
  char s[16];
  if (json_texto(carga, "state", s, sizeof s)) carga = s;
  return strcmp(carga, "online") == 0;
}

static void historial(sensor_t *s, float v, uint32_t s_dia) {
  const int paso = (int)(s_dia / HIST_PASO_S);
  if (paso != s->paso) {             /* empieza un paso nuevo */
    if (s->paso >= 0) {              /* borra lo de hace un día */
      int k = s->paso;
      while (k != paso) {
        k = (k + 1) % (int)HIST_PUNTOS;
        s->dia[k] = HIST_VACIO;
      }
    }
    s->paso = (int16_t)paso;
    s->suma = 0;
    s->n = 0;
  }
  float d = v * 10.0f;               /* décimas, sin desbordar */
  if (d > 32000.0f) d = 32000.0f;
  if (d < -32000.0f) d = -32000.0f;
  s->suma += (int32_t)(d >= 0 ? d + 0.5f : d - 0.5f);
  s->n++;
  s->dia[paso] = (int16_t)(s->suma / (int32_t)s->n);
}

uint32_t panel_mensaje(panel_t *p, const char *tema,
                       const char *carga, uint32_t s_dia) {
  uint32_t cambios = 0;
  char t[96], s[16];
  float v;
  for (int i = 0; i < N_APARATOS; i++) {
    const aparato_cfg_t *c = &APARATOS[i];
    aparato_t *a = &p->ap[i];
    if (c->tipo == TIPO_LUZ_Z2M) {
      snprintf(t, sizeof t, PREFIJO_Z2M "%s", c->tema);
      if (strcmp(tema, t) == 0 &&
          json_texto(carga, "state", s, sizeof s)) {
        confirmar(a, strcmp(s, "ON") == 0);
        if (json_numero(carga, "brightness", &v) && v >= 0 &&
            v <= 254)
          a->brillo = (uint8_t)v;
        cambios |= CAMBIO_APARATO(i);
      }
      snprintf(t, sizeof t, PREFIJO_Z2M "%s/availability", c->tema);
    } else {
      snprintf(t, sizeof t, "%s/estado", c->tema);
      if (strcmp(tema, t) == 0) {
        confirmar(a, strcmp(carga, "ON") == 0);
        cambios |= CAMBIO_APARATO(i);
      }
      snprintf(t, sizeof t, "%s", TEMA_DISPONIBLE_RELES);
    }
    if (strcmp(tema, t) == 0) {
      a->disponible = (uint8_t)es_online(carga);
      cambios |= CAMBIO_APARATO(i);
    }
  }
  for (int j = 0; j < N_SENSORES; j++) {
    const sensor_cfg_t *c = &SENSORES[j];
    if (strcmp(tema, c->tema) != 0) continue;
    int ok = c->clave ? json_numero(carga, c->clave, &v)
                      : sscanf(carga, "%f", &v) == 1;
    if (!ok) continue;
    p->se[j].valor = v;
    p->se[j].valido = 1;
    if (c->historial && s_dia < 86400u)
      historial(&p->se[j], v, s_dia);
    cambios |= CAMBIO_SENSOR(j);
  }
  return cambios;
}

uint32_t panel_tick(panel_t *p, uint32_t t_ms) {
  uint32_t cambios = 0;
  for (int i = 0; i < N_APARATOS; i++) {
    aparato_t *a = &p->ap[i];
    if (a->pendiente &&
        t_ms - a->t_orden >= ESPERA_CONFIRMACION_MS) {
      a->pendiente = 0;
      a->fallo = 1;
      cambios |= CAMBIO_APARATO(i);
    }
  }
  return cambios;
}

/* Lista sin repetidos: estados, disponibilidad y sensores. */
const char *panel_suscripcion(int n, char *buf, size_t nb) {
  int k = 0;
  for (int i = 0; i < N_APARATOS; i++) {
    const aparato_cfg_t *c = &APARATOS[i];
    if (c->tipo == TIPO_LUZ_Z2M) {
      if (k++ == n) return snprintf(buf, nb, PREFIJO_Z2M "%s",
                                    c->tema), buf;
      if (k++ == n) return snprintf(buf, nb, PREFIJO_Z2M
                                    "%s/availability", c->tema), buf;
    } else if (k++ == n) {
      return snprintf(buf, nb, "%s/estado", c->tema), buf;
    }
  }
  if (k++ == n) return snprintf(buf, nb, TEMA_DISPONIBLE_RELES), buf;
  for (int j = 0; j < N_SENSORES; j++) {
    int repetido = 0;
    for (int m = 0; m < j; m++)
      repetido |= strcmp(SENSORES[m].tema, SENSORES[j].tema) == 0;
    if (!repetido && k++ == n)
      return snprintf(buf, nb, "%s", SENSORES[j].tema), buf;
  }
  return NULL;
}
