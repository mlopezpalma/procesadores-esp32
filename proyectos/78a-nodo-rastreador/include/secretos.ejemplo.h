// Plantilla de identidad LoRaWAN y de la geovalla. Cópiala como
// secretos.h (que no se sube al repositorio): la geovalla dice dónde
// vives o dónde guardas lo que rastreas, y eso también es un secreto.
// Las claves, como en el 51d: LoRaWAN 1.0.4, JoinEUI todo ceros y
// DevEUI, AppKey y NwkKey de la consola de TTN (formato «msb»).
#pragma once
#define LORAWAN_JOIN_EUI 0x0000000000000000
#define LORAWAN_DEV_EUI 0x0000000000000000
#define LORAWAN_APP_KEY {0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0}
#define LORAWAN_NWK_KEY {0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0}
#define VALLA_LAT 41.3870     // centro de la geovalla, grados
#define VALLA_LON 2.1700
#define VALLA_RADIO 300.0     // m
