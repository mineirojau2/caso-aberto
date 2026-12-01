# Phase 1 spike, Android: whisper.cpp behind a small JNI bridge (arm64-v8a).
# Built as its own APK on purpose: llama.cpp and whisper.cpp each carry a ggml copy,
# and two copies in one process would clash.
cmake_minimum_required(VERSION 3.22.1)
# Build the native code as Release even in the debug APK. Gradle's debug variant
# otherwise passes CMAKE_BUILD_TYPE=Debug (-O0), which made the spike about 100x slower.
if(NOT CMAKE_BUILD_TYPE STREQUAL "Release")
  set(CMAKE_BUILD_TYPE Release CACHE STRING "" FORCE)
endif()

project(stt_android_spike C CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

include(FetchContent)
set(WHISPER_BUILD_TESTS OFF CACHE BOOL "" FORCE)
set(WHISPER_BUILD_EXAMPLES OFF CACHE BOOL "" FORCE)
set(WHISPER_BUILD_SERVER OFF CACHE BOOL "" FORCE)
set(GGML_NATIVE OFF CACHE BOOL "" FORCE)
set(BUILD_SHARED_LIBS OFF CACHE BOOL "" FORCE)

FetchContent_Declare(
  whisper
  GIT_REPOSITORY https://github.com/ggml-org/whisper.cpp
  GIT_TAG 197887742188b0ca0368e350b6815e57a80e1375   # same pin as engine/spike-stt, MIT
)
FetchContent_MakeAvailable(whisper)

add_library(stt_jni SHARED stt_jni.cpp)
target_link_libraries(stt_jni PRIVATE whisper log)
