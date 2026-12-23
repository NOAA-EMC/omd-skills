# Root-includable CMake module for C/C++/Fortran test instrumentation
# (ASan/UBSan, TSan, Fortran runtime FPE/bounds traps, branch coverage),
# serial GoogleTest discovery, and MPI parallel CTest scheduling.
#
# Include this module in a testing configuration. Attach instrumentation
# explicitly to each production target under test as well as the test runner:
#
#   include(CTest)
#   if(BUILD_TESTING)
#     include(cmake/TestingAndMPI.cmake)
#   endif()
#   add_subdirectory(src)
#   if(BUILD_TESTING)
#     instrument_target(my_prod_lib)
#     add_subdirectory(tests)
#   endif()
#
# Note: In JEDI / ecbuild repositories (`find_package(ecbuild)`), prefer native
# `ecbuild_add_executable` + `ecbuild_add_test(... MPI <N>)` for target wiring.

include_guard(GLOBAL)
include(CTest)
include(GoogleTest)

option(ENABLE_SANITIZERS "Instrument C/C++ libraries and tests with AddressSanitizer + UndefinedBehaviorSanitizer" OFF)
option(ENABLE_TSAN "Instrument C/C++ libraries and tests with ThreadSanitizer (mutually exclusive with ENABLE_SANITIZERS)" OFF)
option(ENABLE_FORTRAN_CHECKS "Instrument Fortran libraries and tests with bounds, signaling-NaN init, and FPE traps" OFF)
option(ENABLE_COVERAGE "Instrument libraries and tests with branch/line coverage counters" OFF)
option(ALLOW_MPI_OVERSUBSCRIBE "Allow Open MPI oversubscription on dedicated CI runners" OFF)
option(ALLOW_MPI_AS_ROOT "Allow OpenMPI execution as root inside containerized CI jobs" OFF)

if(ENABLE_SANITIZERS AND ENABLE_TSAN)
  message(FATAL_ERROR "ENABLE_SANITIZERS (ASan/UBSan) and ENABLE_TSAN cannot be enabled simultaneously.")
endif()

add_library(test_instrumentation_flags INTERFACE)

# Language-scoped C/C++ sanitizer flags so mixed C/C++/Fortran builds never pass
# unsupported C++ UBSan flags to gfortran/ifx compilation steps.
if((ENABLE_SANITIZERS OR ENABLE_TSAN) AND NOT
   CMAKE_CXX_COMPILER_ID MATCHES "Clang|GNU|IntelLLVM")
  message(FATAL_ERROR "Use a supported C++ compiler or adapt the instrumentation flags.")
endif()

if(CMAKE_CXX_COMPILER_ID MATCHES "Clang|GNU|IntelLLVM")
  if(ENABLE_SANITIZERS)
    set(_san_compile "$<$<COMPILE_LANGUAGE:C,CXX>:-fsanitize=address,undefined;-fno-omit-frame-pointer;-fno-sanitize-recover=undefined;-g>")
    target_compile_options(test_instrumentation_flags INTERFACE "${_san_compile}")
    target_link_options(test_instrumentation_flags INTERFACE "$<$<LINK_LANGUAGE:C,CXX>:-fsanitize=address,undefined>")
  elseif(ENABLE_TSAN)
    set(_tsan_compile "$<$<COMPILE_LANGUAGE:C,CXX>:-fsanitize=thread;-fno-omit-frame-pointer;-g>")
    target_compile_options(test_instrumentation_flags INTERFACE "${_tsan_compile}")
    target_link_options(test_instrumentation_flags INTERFACE "$<$<LINK_LANGUAGE:C,CXX>:-fsanitize=thread>")
  endif()

endif()

if(ENABLE_COVERAGE)
  # Instrumented objects need the matching runtime even when another language
  # drives the final link. This template supports one coverage runtime per build.
  set(_coverage_runtime "")
  foreach(_lang IN ITEMS C CXX Fortran)
    if(NOT CMAKE_${_lang}_COMPILER_LOADED)
      continue()
    endif()
    set(_compiler "${CMAKE_${_lang}_COMPILER_ID}")
    if(_compiler STREQUAL "GNU")
      set(_runtime "gcov")
      set(_coverage_compile --coverage)
      set(_coverage_link --coverage)
    elseif(NOT _lang STREQUAL "Fortran" AND
           _compiler MATCHES "^(Clang|AppleClang|IntelLLVM)$")
      set(_runtime "LLVM")
      set(_coverage_compile -fprofile-instr-generate -fcoverage-mapping)
      set(_coverage_link -fprofile-instr-generate)
    else()
      message(FATAL_ERROR
        "ENABLE_COVERAGE does not support ${_lang} compiler '${_compiler}'. Adapt the coverage flags or disable coverage.")
    endif()
    if(_coverage_runtime AND NOT _coverage_runtime STREQUAL _runtime)
      message(FATAL_ERROR
        "ENABLE_COVERAGE does not support mixing ${_coverage_runtime} and ${_runtime} coverage runtimes in one build. Use one coverage toolchain or adapt the runtime linkage.")
    endif()
    set(_coverage_runtime "${_runtime}")
    target_compile_options(test_instrumentation_flags INTERFACE
      "$<$<COMPILE_LANGUAGE:${_lang}>:${_coverage_compile};-O0;-g>")
    target_link_options(test_instrumentation_flags INTERFACE
      "$<$<LINK_LANGUAGE:${_lang}>:${_coverage_link}>")
  endforeach()
endif()

# Fortran runtime bounds, uninitialized signaling-NaN, and FPE traps
if(ENABLE_FORTRAN_CHECKS AND CMAKE_Fortran_COMPILER_ID)
  if(CMAKE_Fortran_COMPILER_ID STREQUAL "GNU")
    set(_fc_flags "$<$<COMPILE_LANGUAGE:Fortran>:-fcheck=all;-fsignaling-nans;-ffpe-trap=invalid,zero,overflow;-finit-real=snan;-finit-integer=-99999999;-fbacktrace;-g>")
  elseif(CMAKE_Fortran_COMPILER_ID MATCHES "IntelLLVM|Intel")
    set(_fc_flags "$<$<COMPILE_LANGUAGE:Fortran>:-check;all,nouninit;-fpe0;-ftrapuv;-traceback;-g>")
  endif()
  if(DEFINED _fc_flags)
    target_compile_options(test_instrumentation_flags INTERFACE "${_fc_flags}")
  else()
    message(FATAL_ERROR "Adapt ENABLE_FORTRAN_CHECKS flags for this Fortran compiler.")
  endif()
endif()

# Call instrument_target(my_prod_lib) for every production target under test.
function(instrument_target target_name)
  if(NOT TARGET ${target_name})
    message(FATAL_ERROR "instrument_target: '${target_name}' is not an existing CMake target.")
  endif()
  target_link_libraries(${target_name} PRIVATE test_instrumentation_flags)
endfunction()

function(add_serial_gtest)
  set(options "")
  set(oneValueArgs TARGET TIMEOUT LABEL)
  set(multiValueArgs SOURCES LIBS)
  cmake_parse_arguments(ARG "${options}" "${oneValueArgs}" "${multiValueArgs}" ${ARGN})

  if(NOT ARG_TARGET OR NOT ARG_SOURCES)
    message(FATAL_ERROR "add_serial_gtest requires TARGET and SOURCES.")
  endif()
  if(NOT ARG_TIMEOUT)
    set(ARG_TIMEOUT 60)
  endif()
  if(NOT ARG_LABEL)
    set(ARG_LABEL unit)
  endif()

  add_executable(${ARG_TARGET} ${ARG_SOURCES})
  target_link_libraries(${ARG_TARGET}
    PRIVATE
      ${ARG_LIBS}
      GTest::gtest_main
      test_instrumentation_flags
  )

  gtest_discover_tests(${ARG_TARGET}
    DISCOVERY_MODE PRE_TEST
    DISCOVERY_TIMEOUT 30
    PROPERTIES
      LABELS "${ARG_LABEL}"
      TIMEOUT ${ARG_TIMEOUT}
      ENVIRONMENT "ASAN_OPTIONS=detect_leaks=1:halt_on_error=1:abort_on_error=1"
  )
endfunction()

function(add_mpi_gtest)
  set(options "")
  set(oneValueArgs TARGET TIMEOUT)
  set(multiValueArgs SOURCES LIBS RANKS LABELS)
  cmake_parse_arguments(ARG "${options}" "${oneValueArgs}" "${multiValueArgs}" ${ARGN})

  if(NOT ARG_TARGET OR NOT ARG_SOURCES)
    message(FATAL_ERROR "add_mpi_gtest requires TARGET and SOURCES (including mpi_gtest_main.cpp).")
  endif()
  if(NOT ARG_RANKS)
    set(ARG_RANKS 1 3 4)
  endif()
  if(NOT ARG_TIMEOUT)
    set(ARG_TIMEOUT 120)
  endif()
  if(NOT ARG_LABELS)
    set(ARG_LABELS "mpi;parallel")
  endif()

  find_package(MPI REQUIRED COMPONENTS CXX)

  add_executable(${ARG_TARGET} ${ARG_SOURCES})
  target_link_libraries(${ARG_TARGET}
    PRIVATE
      ${ARG_LIBS}
      MPI::MPI_CXX
      GTest::gtest
      test_instrumentation_flags
  )

  set(_mpi_env
    "UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1"
    "ASAN_OPTIONS=detect_leaks=0:halt_on_error=1:abort_on_error=1"
  )
  if(ENABLE_SANITIZERS)
    # Open MPI's memory patcher can conflict with ASan during MPI_Init.
    # Scope this workaround to diagnostic tests, not performance runs.
    # https://github.com/open-mpi/ompi/issues/13069
    list(APPEND _mpi_env "OMPI_MCA_memory=^patcher")
  endif()
  if(ALLOW_MPI_OVERSUBSCRIBE)
    # Open MPI 4 uses OMPI's MCA parameter; Open MPI 5 uses PRRTE's.
    list(APPEND _mpi_env
      "OMPI_MCA_rmaps_base_oversubscribe=1"
      "PRTE_MCA_rmaps_default_mapping_policy=:oversubscribe"
    )
  endif()
  if(ALLOW_MPI_AS_ROOT)
    list(APPEND _mpi_env
      "OMPI_ALLOW_RUN_AS_ROOT=1"
      "OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1"
    )
  endif()

  foreach(np IN LISTS ARG_RANKS)
    set(test_name "${ARG_TARGET}_np${np}")
    add_test(
      NAME ${test_name}
      COMMAND
        ${MPIEXEC_EXECUTABLE} ${MPIEXEC_NUMPROC_FLAG} ${np}
        ${MPIEXEC_PREFLAGS} $<TARGET_FILE:${ARG_TARGET}> ${MPIEXEC_POSTFLAGS}
    )
    set_tests_properties(${test_name} PROPERTIES
      PROCESSORS ${np}
      LABELS "${ARG_LABELS}"
      TIMEOUT ${ARG_TIMEOUT}
      ENVIRONMENT "${_mpi_env}"
    )
  endforeach()
endfunction()
