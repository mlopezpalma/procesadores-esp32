// Plantilla de la clave compartida. Cópiala como secretos.h (que no se
// sube al repositorio) y pon 16 bytes al azar, los mismos en las dos
// placas. Por ejemplo:
//   python -c "import os; print(os.urandom(16).hex())"
#pragma once
#define CLAVE_LORA {0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, \
                    0x08, 0x09, 0x0a, 0x0b, 0x0c, 0x0d, 0x0e, 0x0f}
