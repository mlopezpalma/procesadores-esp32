// Plantilla de identidad LoRaWAN. Cópiala como secretos.h (que no se
// sube al repositorio) y pega lo que da la consola de TTN al registrar
// el nodo a mano: LoRaWAN 1.0.4, JoinEUI todo ceros, y DevEUI, AppKey
// y NwkKey generados por la consola (formato «msb» con el botón <>).
#pragma once
#define LORAWAN_JOIN_EUI 0x0000000000000000
#define LORAWAN_DEV_EUI 0x0000000000000000
#define LORAWAN_APP_KEY {0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0}
#define LORAWAN_NWK_KEY {0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0}
