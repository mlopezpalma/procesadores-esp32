/* LVGL 9.6 del simulador del panel: igual que include/lv_conf.h de
 * 79a, sin el monitor de rendimiento (en el PC no mide la placa). */
#ifndef LV_CONF_H
#define LV_CONF_H
#define LV_COLOR_FORMAT_DEFAULT LV_COLOR_FORMAT_RGB565
#define LV_MEM_SIZE (96 * 1024)
#define LV_DEF_REFR_PERIOD 33
#define LV_USE_OS LV_OS_NONE
#define LV_FONT_MONTSERRAT_14 1
#define LV_FONT_DEFAULT &lv_font_montserrat_14
#define LV_USE_LOG 0
#define LV_BUILD_EXAMPLES 0
#endif
