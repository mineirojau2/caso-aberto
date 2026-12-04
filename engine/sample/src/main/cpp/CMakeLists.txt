# llama.cpp behind a small JNI bridge for the text dialogue (Boca v0, arm64-v8a). Same pin as the LLM spike.
cmake_minimum_required(VERSION 3.22.1)
# Build the native code as Release even in the debug APK. Gradle's debug variant
# otherwise passes CMAKE_BUILD_TYPE=Debug (-O0), which made the spike about 100x slower.
if(NOT CMAKE_BUILD_TYPE STREQUAL "Release")
  set(CMAKE_BUILD_TYPE Release CACHE STRING "" FORCE)
endif()

project(imaginarium_sample_llm C CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

include(FetchContent)
set(LLAMA_STANDALONE OFF CACHE BOOL "" FORCE)
set(LLAMA_BUILD_TESTS OFF CACHE BOOL "" FORCE)
set(LLAMA_BUILD_EXAMPLES OFF CACHE BOOL "" FORCE)
set(LLAMA_BUILD_TOOLS OFF CACHE BOOL "" FORCE)
set(LLAMA_BUILD_SERVER OFF CACHE BOOL "" FORCE)
set(LLAMA_CURL OFF CACHE BOOL "" FORCE)
set(GGML_NATIVE OFF CACHE BOOL "" FORCE)
set(BUILD_SHARED_LIBS OFF CACHE BOOL "" FORCE)

FetchContent_Declare(
  llama
  GIT_REPOSITORY https://github.com/ggml-org/llama.cpp
  GIT_TAG 75bfc7de2e3ef91254aae7dac51a382465b66e76   # same pin as engine/spike-llm, MIT
)
FetchContent_MakeAvailable(llama)

add_library(llm_jni SHARED llm_jni.cpp)
target_link_libraries(llm_jni PRIVATE llama log)
