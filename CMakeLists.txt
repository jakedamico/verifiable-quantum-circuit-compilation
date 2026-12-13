cmake_minimum_required(VERSION 3.28)
project(vqcc CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()
# kickmix upstream builds with -O3 and asserts on; keep both.
set(CMAKE_CXX_FLAGS_RELEASE "-O3")
set(CMAKE_CXX_FLAGS_DEBUG "-O1 -g -fno-omit-frame-pointer -fsanitize=address,undefined")

# Built for this machine (Ryzen 7 9800X3D). PLAN.md section 3 has the numbers.
set(VQCC_MARCH "znver5" CACHE STRING "-march value")
add_compile_options(-march=${VQCC_MARCH} -fno-strict-aliasing)
add_link_options(-fuse-ld=mold)
if(CMAKE_BUILD_TYPE STREQUAL "Debug")
  add_link_options(-fsanitize=address,undefined)
endif()

find_program(CCACHE ccache)
if(CCACHE)
  set(CMAKE_CXX_COMPILER_LAUNCHER ${CCACHE})
endif()

# ---- kickmix (vendor/, fetched by scripts/fetch_kickmix.sh) ----
set(KM ${CMAKE_SOURCE_DIR}/vendor/qualtran/kickmix)
if(NOT EXISTS ${KM}/src/kickmix/sim/sim.h)
  message(FATAL_ERROR "kickmix source missing: run scripts/fetch_kickmix.sh")
endif()
file(GLOB_RECURSE KM_SRC CONFIGURE_DEPENDS ${KM}/src/*.cc)
set(KM_PYBIND ${KM_SRC})
list(FILTER KM_PYBIND INCLUDE REGEX "\\.pybind\\.cc$")
list(FILTER KM_SRC EXCLUDE REGEX "\\.(test|perf|pybind)\\.cc$")
list(FILTER KM_SRC EXCLUDE REGEX "/main\\.cc$")

add_library(kickmix STATIC ${KM_SRC})
target_include_directories(kickmix SYSTEM PUBLIC ${KM}/src)
set_target_properties(kickmix PROPERTIES POSITION_INDEPENDENT_CODE ON)

# The upstream command-line tool.
add_executable(kickmix_cli ${KM}/src/kickmix/main.cc)
target_include_directories(kickmix_cli PRIVATE ${KM}/src/kickmix)
target_link_libraries(kickmix_cli PRIVATE kickmix)
set_target_properties(kickmix_cli PROPERTIES OUTPUT_NAME kickmix)

# The simulator-width benchmark behind bench/README.md.
add_executable(spinwide bench/wide.cc)
target_link_libraries(spinwide PRIVATE kickmix)

# ---- the instruction-level kit (kit/): verifiers, cost model, profiler, tracer ----
file(GLOB VQ_KIT_SRC CONFIGURE_DEPENDS ${CMAKE_SOURCE_DIR}/kit/*.cc)
add_library(vqkit STATIC ${VQ_KIT_SRC})
target_include_directories(vqkit PUBLIC ${CMAKE_SOURCE_DIR})
target_link_libraries(vqkit PUBLIC kickmix)
target_compile_options(vqkit PRIVATE -Wall -Wextra -Wno-unused-parameter)
find_package(Threads REQUIRED)
target_link_libraries(vqkit PUBLIC Threads::Threads)

add_executable(vqk tools/vqk.cc)
target_link_libraries(vqk PRIVATE vqkit)

# What per-shot counting costs (bench/README.md, section 3).
add_executable(spincount bench/count.cc)
target_link_libraries(spincount PRIVATE vqkit)

# Circuit generators: gen/<task>/<name>.cc builds the executable gen_<task>_<name>.
file(GLOB VQ_GEN_SRC CONFIGURE_DEPENDS ${CMAKE_SOURCE_DIR}/gen/*/*.cc)
foreach(src ${VQ_GEN_SRC})
  get_filename_component(name ${src} NAME_WE)
  get_filename_component(dir ${src} DIRECTORY)
  get_filename_component(task ${dir} NAME)
  add_executable(gen_${task}_${name} ${src})
  target_link_libraries(gen_${task}_${name} PRIVATE vqkit)
endforeach()

# ---- the Python extension, same source, built for this CPU ----
# The pip build passes -mno-avx, so Python's 256-wide simulator runs on scalar
# code; this one runs the official verifier scripts on AVX2.
option(VQCC_PYTHON "Build the kickmix Python extension" ON)
if(VQCC_PYTHON)
  find_package(Python 3.13 EXACT COMPONENTS Interpreter Development.Module REQUIRED)
  find_package(pybind11 CONFIG REQUIRED)
  pybind11_add_module(kickmix_py MODULE ${KM_SRC} ${KM_PYBIND})
  target_include_directories(kickmix_py SYSTEM PRIVATE ${KM}/src)
  target_compile_definitions(kickmix_py PRIVATE VERSION_INFO=0.1.dev0+vqcc)
  set_target_properties(kickmix_py PROPERTIES
    OUTPUT_NAME kickmix
    LIBRARY_OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR}/py)
endif()
