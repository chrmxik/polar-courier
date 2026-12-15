cmake_minimum_required(VERSION 3.16)
project(PolarCourier LANGUAGES C)

if(WIN32)
    set(adapter src/windows.c)
else()
    set(adapter src/unix.c)
endif()

add_executable(polar-courier src/terminal.c src/vm.c ${adapter})
set_target_properties(polar-courier PROPERTIES
    C_STANDARD 11 C_STANDARD_REQUIRED YES
    RUNTIME_OUTPUT_DIRECTORY "$<1:${CMAKE_BINARY_DIR}>")

# A checked-in copy allows an offline build with just a C compiler and CMake.
find_package(Python3 3.8 QUIET COMPONENTS Interpreter)
if(Python3_Interpreter_FOUND)
    set(data_dir "${CMAKE_CURRENT_BINARY_DIR}/generated")
    add_custom_command(
        OUTPUT "${data_dir}/data.h"
        COMMAND "${Python3_EXECUTABLE}" tools/assemble.py "${data_dir}"
        WORKING_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}"
        DEPENDS tools/assemble.py game/rules.relay game/levels.json
        VERBATIM)
    target_sources(polar-courier PRIVATE "${data_dir}/data.h")
else()
    message(STATUS "Using preassembled game data from generated/data.h")
    set(data_dir "${CMAKE_CURRENT_SOURCE_DIR}/generated")
endif()
target_include_directories(polar-courier PRIVATE "${data_dir}")

add_custom_target(run COMMAND "$<TARGET_FILE:polar-courier>"
    DEPENDS polar-courier USES_TERMINAL VERBATIM)
enable_testing()
add_test(NAME complete_game COMMAND "${CMAKE_COMMAND}"
    "-DGAME=$<TARGET_FILE:polar-courier>" -P "${CMAKE_CURRENT_SOURCE_DIR}/tests/play.cmake")
if(Python3_Interpreter_FOUND)
    add_test(NAME packaged_rules COMMAND "${CMAKE_COMMAND}" -E compare_files
        "${data_dir}/data.h" "${CMAKE_CURRENT_SOURCE_DIR}/generated/data.h")
endif()
