/* LVGL 9.6 en el PC. Igual que include/lv_conf.h de los proyectos
 * 37x, más el controlador SDL (CMake pone LV_USE_SDL a 0 o a 1). */
#ifndef LV_CONF_H
#define LV_CONF_H

#define LV_COLOR_FORMAT_DEFAULT LV_COLOR_FORMAT_RGB565
#define LV_MEM_SIZE (256 * 1024)       /* en el PC sobra memoria */
#define LV_DEF_REFR_PERIOD 20
#define LV_USE_OS LV_OS_NONE
#define LV_FONT_MONTSERRAT_14 1
#define LV_FONT_MONTSERRAT_20 1
#define LV_FONT_MONTSERRAT_28 1
#define LV_USE_LOG 0
#define LV_BUILD_EXAMPLES 0

#ifndef LV_USE_SDL
#define LV_USE_SDL 0
#endif
#define LV_SDL_INCLUDE_PATH <SDL2/SDL.h>

#endif
