# Patches piper1-gpl's libpiper/CMakeLists.txt so it can be cross-compiled for Android.
# Run by FetchContent as PATCH_COMMAND with -DPIPER_ROOT=<SOURCE_DIR>. Idempotent.
#  1. Forwards the NDK toolchain into the espeak-ng and open_jtalk ExternalProject builds.
#     Without it they are built for the host and the Android link fails.
#  2. Stops find_library from re-rooting the onnxruntime path under the NDK sysroot.
#  3. Reads setup.py relative to libpiper itself. The upstream path is relative to
#     CMAKE_SOURCE_DIR, which is the app's CMake project when libpiper is built as a subdirectory.
if(NOT DEFINED PIPER_ROOT)
  message(FATAL_ERROR "patch_piper.cmake needs -DPIPER_ROOT=<piper source root>")
endif()

set(piper_cmake "${PIPER_ROOT}/libpiper/CMakeLists.txt")
file(READ "${piper_cmake}" content)

if(NOT content MATCHES "PIPER_TOOLCHAIN_ARGS")
  string(FIND "${content}" "ExternalProject_Add(espeak_ng_external" espeak_pos)
  if(espeak_pos EQUAL -1)
    message(FATAL_ERROR "libpiper changed: espeak_ng_external not found; re-check the patch")
  endif()
  string(REPLACE "ExternalProject_Add(espeak_ng_external" [=[
# Forward the Android toolchain (if any) into the espeak-ng and open_jtalk builds.
set(PIPER_TOOLCHAIN_ARGS "")
if(CMAKE_TOOLCHAIN_FILE)
    list(APPEND PIPER_TOOLCHAIN_ARGS
        -DCMAKE_TOOLCHAIN_FILE=${CMAKE_TOOLCHAIN_FILE}
        -DANDROID_ABI=${ANDROID_ABI}
        -DANDROID_PLATFORM=${ANDROID_PLATFORM})
endif()

ExternalProject_Add(espeak_ng_external]=] content "${content}")
  string(REPLACE "    CMAKE_ARGS\n" [=[    CMAKE_ARGS
        ${PIPER_TOOLCHAIN_ARGS}
]=] content "${content}")
endif()

if(NOT content MATCHES "NO_CMAKE_FIND_ROOT_PATH")
  string(FIND "${content}" [=[find_library(ONNXRUNTIME_LIB NAMES onnxruntime PATHS ${ONNXRUNTIME_DIR}/lib REQUIRED)]=] onnx_pos)
  if(onnx_pos EQUAL -1)
    message(FATAL_ERROR "libpiper changed: onnxruntime find_library not found; re-check the patch")
  endif()
  string(REPLACE [=[find_library(ONNXRUNTIME_LIB NAMES onnxruntime PATHS ${ONNXRUNTIME_DIR}/lib REQUIRED)]=]
                 [=[find_library(ONNXRUNTIME_LIB NAMES onnxruntime PATHS ${ONNXRUNTIME_DIR}/lib REQUIRED NO_CMAKE_FIND_ROOT_PATH)]=]
                 content "${content}")
endif()

if(content MATCHES "file\\(READ \\$\\{CMAKE_SOURCE_DIR\\}/\\.\\./setup\\.py")
  string(REPLACE [=[file(READ ${CMAKE_SOURCE_DIR}/../setup.py]=]
                 [=[file(READ ${CMAKE_CURRENT_SOURCE_DIR}/../setup.py]=]
                 content "${content}")
endif()

file(WRITE "${piper_cmake}" "${content}")
message(STATUS "libpiper patched for Android: ${piper_cmake}")
