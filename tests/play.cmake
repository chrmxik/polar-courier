execute_process(COMMAND "${GAME}" INPUT_FILE "${CMAKE_CURRENT_LIST_DIR}/moves.txt"
    OUTPUT_VARIABLE output RESULT_VARIABLE result TIMEOUT 10)
if(NOT result STREQUAL "0" OR NOT output MATCHES "All routes complete!")
    message(FATAL_ERROR "Game did not complete all routes (exit ${result})")
endif()
