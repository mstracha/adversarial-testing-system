cmake_minimum_required(VERSION 3.25)

project(ats_tci_real_time_bridge LANGUAGES CXX)

# Each bridge binary compiles in exactly one reviewed identity, with no default.
set(TARGET_PROFILE "" CACHE STRING "Reviewed real-thread target profile")
set(TCI_SOURCE_DIR "" CACHE PATH "Absolute path to the pinned TCI checkout")
set(TCI_SOURCE_COMMIT "" CACHE STRING "Verified TCI checkout commit")

if(TARGET_PROFILE STREQUAL "tci-real-thread-v1.0.1-candidate")
  # Locally corrected inclusive-minimum candidate checkout, never a published release.
  set(_TCI_PIN "f1b804f43ee8ba5d0a1b9cee15ec3fa6e6b444d1")
elseif(TARGET_PROFILE STREQUAL "tci-real-thread-v1.0.1-corrected")
  set(_TCI_PIN "4f3b869c86f6a2b1edea70243027f849c0e5d6d8")
  if(NOT CMAKE_GENERATOR STREQUAL "NMake Makefiles" OR NOT CMAKE_BUILD_TYPE STREQUAL "Release"
     OR NOT MSVC OR NOT CMAKE_CXX_COMPILER_VERSION STREQUAL "19.50.35720.0"
     OR NOT CMAKE_CXX_COMPILER_ARCHITECTURE_ID STREQUAL "x64")
    message(FATAL_ERROR "Corrected profile requires the reviewed MSVC x64 NMake Release build")
  endif()
else()
  message(FATAL_ERROR "TARGET_PROFILE must name a reviewed real-thread target identity")
endif()

if(NOT IS_ABSOLUTE "${TCI_SOURCE_DIR}")
  message(FATAL_ERROR "TCI_SOURCE_DIR must be an explicit absolute pinned checkout")
endif()
if(NOT TCI_SOURCE_COMMIT STREQUAL _TCI_PIN)
  message(FATAL_ERROR "TCI_SOURCE_COMMIT does not match the reviewed commit for ${TARGET_PROFILE}")
endif()
if(NOT EXISTS "${TCI_SOURCE_DIR}/CMakeLists.txt")
  message(FATAL_ERROR "TCI_SOURCE_DIR is not a complete checkout")
endif()
if(TARGET_PROFILE STREQUAL "tci-real-thread-v1.0.1-corrected")
  execute_process(
    COMMAND git -C "${TCI_SOURCE_DIR}" rev-parse HEAD
    RESULT_VARIABLE _TCI_HEAD_STATUS OUTPUT_VARIABLE _TCI_HEAD OUTPUT_STRIP_TRAILING_WHITESPACE)
  execute_process(
    COMMAND git --no-optional-locks -C "${TCI_SOURCE_DIR}" status --porcelain=v1 --untracked-files=all
    RESULT_VARIABLE _TCI_DIRTY_STATUS OUTPUT_VARIABLE _TCI_DIRTY OUTPUT_STRIP_TRAILING_WHITESPACE)
  if(NOT _TCI_HEAD_STATUS STREQUAL "0" OR NOT _TCI_HEAD STREQUAL _TCI_PIN
     OR NOT _TCI_DIRTY_STATUS STREQUAL "0" OR NOT _TCI_DIRTY STREQUAL "")
    message(FATAL_ERROR "Corrected profile requires a clean checkout at its pinned commit")
  endif()
endif()

set(BUILD_TESTING OFF CACHE BOOL "" FORCE)

# The static runtime policy is a global default and must be established before the pinned TCI
# subdirectory is added, so the pinned static library and the bridge are compiled against the same
# runtime. A target property set after add_subdirectory only reaches the bridge and would let the
# two halves of one link mix static and DLL runtimes.
set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")
if(TARGET_PROFILE STREQUAL "tci-real-thread-v1.0.1-corrected")
  add_compile_options(/Z7 /guard:cf)
endif()

add_subdirectory("${TCI_SOURCE_DIR}" "${CMAKE_CURRENT_BINARY_DIR}/tci" EXCLUDE_FROM_ALL)

if(NOT TARGET teleoperation_command_interpolator)
  message(FATAL_ERROR "Pinned TCI target teleoperation_command_interpolator is missing")
endif()

add_executable(ats_tci_real_time_bridge main.cpp)
target_compile_features(ats_tci_real_time_bridge PRIVATE cxx_std_17)
set_target_properties(
  ats_tci_real_time_bridge
  PROPERTIES
    CXX_EXTENSIONS OFF
    MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>"
)
target_link_libraries(ats_tci_real_time_bridge PRIVATE teleoperation_command_interpolator)
if(TARGET_PROFILE STREQUAL "tci-real-thread-v1.0.1-corrected")
  target_link_options(ats_tci_real_time_bridge PRIVATE /guard:cf /DEBUG:NONE)
endif()
target_compile_definitions(
  ats_tci_real_time_bridge
  PRIVATE
    ATS_TCI_PROFILE_ID="${TARGET_PROFILE}"
    ATS_TCI_SOURCE_COMMIT="${TCI_SOURCE_COMMIT}"
)

if(MSVC)
  target_compile_options(ats_tci_real_time_bridge PRIVATE /W4 /permissive-)
endif()
