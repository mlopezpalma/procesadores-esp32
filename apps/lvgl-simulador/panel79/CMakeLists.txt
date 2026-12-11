# Simulador del panel domótico del libro en el PC: compila la
# misma interfaz y la misma lógica del proyecto 79a con LVGL 9.6.
#   cmake -S . -B build -DLVGL_DIR=/ruta/a/lvgl   (o se descarga v9.6.0)
#   cmake --build build -j
# Sin SDL2 solo se compila «capturas», que dibuja en memoria.
cmake_minimum_required(VERSION 3.16)
project(simulador_panel79 C)
set(CMAKE_C_STANDARD 99)

set(LVGL_DIR "" CACHE PATH "carpeta de LVGL 9.6.0 (vacío: se descarga)")
if(NOT LVGL_DIR)
  include(FetchContent)
  FetchContent_Declare(lvgl
    GIT_REPOSITORY https://github.com/lvgl/lvgl.git
    GIT_TAG v9.6.0 GIT_SHALLOW TRUE)
  FetchContent_Populate(lvgl)
  set(LVGL_DIR ${lvgl_SOURCE_DIR})
endif()
if(NOT SDL2_LIBRARIES)
  find_package(SDL2 QUIET)
endif()
if(SDL2_LIBRARIES)
  set(USAR_SDL 1)
else()
  set(USAR_SDL 0)
  message(STATUS "Sin SDL2: solo se compila el programa de capturas")
endif()

set(P79 ${CMAKE_CURRENT_SOURCE_DIR}/../../../proyectos/79a-panel-domotico/src)
file(GLOB_RECURSE LVGL_FUENTES ${LVGL_DIR}/src/*.c)
add_library(lvgl79 STATIC ${LVGL_FUENTES} ${P79}/ui_panel.c
            ${P79}/panel_logica.c ${P79}/recursos/fuente_20.c
            ${P79}/recursos/fuente_48.c)
target_compile_definitions(lvgl79 PUBLIC LV_CONF_INCLUDE_SIMPLE
                           LV_USE_SDL=${USAR_SDL})
target_include_directories(lvgl79 PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}
                           ${LVGL_DIR} ${P79})
if(USAR_SDL)
  target_include_directories(lvgl79 PUBLIC ${SDL2_INCLUDE_DIRS})
  target_link_libraries(lvgl79 PUBLIC ${SDL2_LIBRARIES})
  add_executable(panel79 main_sdl.c)
  target_link_libraries(panel79 lvgl79 m)
endif()
add_executable(capturas79 capturas.c)
target_link_libraries(capturas79 lvgl79 m)
