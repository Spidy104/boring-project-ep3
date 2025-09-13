cmake_minimum_required(VERSION 3.14)
project(fir_ext LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)

# --- Force Python detection to use the venv interpreter
# (replace this path with your actual venv python path if needed)
set(Python3_EXECUTABLE "/home/dibo/Projects/fir-filter-sim/py/.venv/bin/python3")
set(Python3_INCLUDE_DIR "/usr/include/python3.13")
set(Python3_LIBRARY "/usr/lib64/libpython3.13.so")

# --- Find Python3 development
find_package(Python3 COMPONENTS Interpreter Development REQUIRED)

# Debug info (helps you see what CMake actually picked up)
message(STATUS "Python3_EXECUTABLE: ${Python3_EXECUTABLE}")
message(STATUS "Python3_VERSION: ${Python3_VERSION}")
message(STATUS "Python3_INCLUDE_DIRS: ${Python3_INCLUDE_DIRS}")
message(STATUS "Python3_LIBRARIES: ${Python3_LIBRARIES}")

# --- Let pybind11 know to use modern FindPython
set(PYBIND11_FINDPYTHON ON)

find_package(pybind11 CONFIG REQUIRED)

include_directories(${CMAKE_CURRENT_SOURCE_DIR})

pybind11_add_module(fir_ext
        bindings.cpp
        fir.cpp
)

set_target_properties(fir_ext PROPERTIES
        LIBRARY_OUTPUT_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/../py"
)

target_compile_options(fir_ext PRIVATE -O3 -DNDEBUG)
