# Simulador de LVGL 9.6 en el PC (capítulo 37): la misma interfaz del
# termostato (proyectos/37b-termostato/src) en una ventana SDL2 y, sin
# SDL, un programa que guarda capturas de las dos pantallas.
#   cmake -S . -B build -DLVGL_DIR=/ruta/a/lvgl   (o se descarga v9.6.0)
#   cmake --build build -j
cmake_minimum_required(VERSION 3.16)
project(simulador_lvgl C)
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

# SDL2: con el paquete de desarrollo del sistema (find_package) o a mano
# con -DSDL2_INCLUDE_DIRS=… -DSDL2_LIBRARIES=…
if(NOT SDL2_LIBRARIES)
  find_package(SDL2 QUIET)
endif()
if(SDL2_LIBRARIES)
  set(USAR_SDL 1)
else()
  set(USAR_SDL 0)
  message(STATUS "Sin SDL2: solo se compila el programa de capturas")
endif()

set(UI ${CMAKE_CURRENT_SOURCE_DIR}/../../proyectos/37b-termostato/src)
file(GLOB_RECURSE LVGL_FUENTES ${LVGL_DIR}/src/*.c)
add_library(lvgl STATIC ${LVGL_FUENTES} ${UI}/ui_termostato.c
            ${UI}/recursos/fuente_20.c ${UI}/recursos/fuente_48.c
            ${UI}/recursos/icono_llama.c)
target_compile_definitions(lvgl PUBLIC LV_CONF_INCLUDE_SIMPLE
                           LV_USE_SDL=${USAR_SDL})
target_include_directories(lvgl PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}
                           ${LVGL_DIR} ${UI})
if(USAR_SDL)
  target_include_directories(lvgl PUBLIC ${SDL2_INCLUDE_DIRS})
  target_link_libraries(lvgl PUBLIC ${SDL2_LIBRARIES})
  add_executable(simulador main_sdl.c)
  target_link_libraries(simulador lvgl m)
endif()
add_executable(capturas capturas.c)
target_link_libraries(capturas lvgl m)
