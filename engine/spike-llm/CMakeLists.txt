# Phase 1 spike: llama.cpp runtime on a host build (not the Android app yet).
# llama.cpp is pinned to one commit so the spike can be repeated.
cmake_minimum_required(VERSION 3.16)
project(imaginarium_spike_llm CXX C)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

include(FetchContent)
set(LLAMA_STANDALONE OFF CACHE BOOL "" FORCE)
set(LLAMA_BUILD_TESTS OFF CACHE BOOL "" FORCE)
set(LLAMA_BUILD_EXAMPLES OFF CACHE BOOL "" FORCE)
set(LLAMA_BUILD_TOOLS OFF CACHE BOOL "" FORCE)
set(LLAMA_BUILD_SERVER OFF CACHE BOOL "" FORCE)
set(LLAMA_CURL OFF CACHE BOOL "" FORCE)
set(BUILD_SHARED_LIBS OFF CACHE BOOL "" FORCE)

FetchContent_Declare(
  llama
  GIT_REPOSITORY https://github.com/ggml-org/llama.cpp
  GIT_TAG 75bfc7de2e3ef91254aae7dac51a382465b66e76   # master, 2026-12-01, MIT
)
FetchContent_MakeAvailable(llama)

add_executable(llm_spike src/llm_spike.cpp)
target_link_libraries(llm_spike PRIVATE llama)
target_compile_features(llm_spike PRIVATE cxx_std_17)
