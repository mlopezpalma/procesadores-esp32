// Configuración de LVGL 9.6 del panel domótico (capítulo 79). Solo
// las opciones que cambian; el resto, de lv_conf_internal.h.
// platformio.ini la encuentra con -D LV_CONF_INCLUDE_SIMPLE.
#ifndef LV_CONF_H
#define LV_CONF_H

#define LV_COLOR_FORMAT_DEFAULT LV_COLOR_FORMAT_RGB565  // 2 B/píxel
#define LV_MEM_SIZE (96 * 1024)        // montón propio de LVGL
#define LV_DEF_REFR_PERIOD 33          // ms: como mucho 30 fps
#define LV_USE_OS LV_OS_NONE           // LVGL solo en una tarea

// Monitor de rendimiento: fps y % de CPU en una esquina
#define LV_USE_SYSMON 1
#define LV_USE_PERF_MONITOR 1
#define LV_USE_PERF_MONITOR_POS LV_ALIGN_BOTTOM_RIGHT

#define LV_FONT_MONTSERRAT_14 1        // la del monitor
#define LV_FONT_DEFAULT &lv_font_montserrat_14

#define LV_USE_LOG 0
#define LV_BUILD_EXAMPLES 0

#endif
