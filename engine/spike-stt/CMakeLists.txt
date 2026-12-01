# Phase 1 spike: whisper.cpp speech recognition on a host build (not the Android app yet).
cmake_minimum_required(VERSION 3.16)
project(imaginarium_spike_stt C CXX)

include(FetchContent)
set(WHISPER_BUILD_TESTS OFF CACHE BOOL "" FORCE)
set(WHISPER_BUILD_EXAMPLES ON CACHE BOOL "" FORCE)
set(WHISPER_BUILD_SERVER OFF CACHE BOOL "" FORCE)
set(BUILD_SHARED_LIBS OFF CACHE BOOL "" FORCE)

FetchContent_Declare(
  whisper
  GIT_REPOSITORY https://github.com/ggml-org/whisper.cpp
  GIT_TAG 197887742188b0ca0368e350b6815e57a80e1375   # master, 2026-12-01, MIT
)
FetchContent_MakeAvailable(whisper)
