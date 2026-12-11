// Configuración de LVGL 9.6 para el libro. Solo se escriben las
// opciones que cambian: el resto toma su valor por defecto en
// lv_conf_internal.h. platformio.ini la encuentra con
// -D LV_CONF_INCLUDE_SIMPLE -I include.
#ifndef LV_CONF_H
#define LV_CONF_H

#define LV_COLOR_FORMAT_DEFAULT LV_COLOR_FORMAT_RGB565  // 2 B/píxel
#define LV_MEM_SIZE (48 * 1024)        // montón propio de LVGL
#define LV_DEF_REFR_PERIOD 20          // ms: como mucho 50 fps
#define LV_USE_OS LV_OS_NONE           // LVGL solo en una tarea

// Monitor de rendimiento: fps y % de CPU en una esquina
#define LV_USE_SYSMON 1
#define LV_USE_PERF_MONITOR 1
#define LV_USE_PERF_MONITOR_POS LV_ALIGN_BOTTOM_RIGHT

// Fuentes incluidas (solo ASCII: las tildes, en 37b)
#define LV_FONT_MONTSERRAT_14 1
#define LV_FONT_MONTSERRAT_20 1
#define LV_FONT_MONTSERRAT_28 1
#define LV_FONT_DEFAULT &lv_font_montserrat_14

#define LV_USE_LOG 0
#define LV_BUILD_EXAMPLES 0

#endif
