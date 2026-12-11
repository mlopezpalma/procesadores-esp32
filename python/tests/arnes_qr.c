/* Arnés de pruebas del capítulo 67: lee un PGM, lo pasa por quirc
 * (la misma copia que usa el proyecto 67f) e imprime cada código. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "quirc.h"

static struct quirc_code codigo;   /* grandes: fuera de la pila */
static struct quirc_data datos;

int main(int argc, char **argv) {
	int w, h, maximo, i, n;
	char tipo[3] = {0};
	FILE *f;
	struct quirc *q;
	uint8_t *img;

	if (argc < 2 || !(f = fopen(argv[1], "rb")))
		return 2;
	if (fscanf(f, "%2s %d %d %d", tipo, &w, &h, &maximo) != 4)
		return 3;
	fgetc(f);
	q = quirc_new();
	if (!q || quirc_resize(q, w, h) < 0)
		return 4;
	img = quirc_begin(q, NULL, NULL);
	if (fread(img, 1, (size_t)w * h, f) != (size_t)w * h)
		return 5;
	fclose(f);
	quirc_end(q);
	n = quirc_count(q);
	printf("%d\n", n);
	for (i = 0; i < n; i++) {
		quirc_extract(q, i, &codigo);
		if (quirc_decode(&codigo, &datos) == QUIRC_ERROR_DATA_ECC) {
			quirc_flip(&codigo);
		}
		if (quirc_decode(&codigo, &datos) == QUIRC_SUCCESS)
			printf("%d %s\n", datos.version, (char *)datos.payload);
		else
			printf("error\n");
	}
	quirc_destroy(q);
	return 0;
}
