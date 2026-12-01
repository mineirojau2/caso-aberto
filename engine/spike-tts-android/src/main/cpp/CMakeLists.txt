# Phase 1 spike, Android: Piper (libpiper, piper1-gpl) behind a small JNI bridge (arm64-v8a).
# INTERNAL USE ONLY. piper1-gpl and espeak-ng are GPL-3.0; see docs/third_party.md before any release.
# Built as its own APK, like the llama and whisper spikes, so no ggml copy is shared.
cmake_minimum_required(VERSION 3.26)
# Build native code as Release even in the debug APK (see the STT spike notes: -O0 was ~100x slower).
if(NOT CMAKE_BUILD_TYPE STREQUAL "Release")
  set(CMAKE_BUILD_TYPE Release CACHE STRING "" FORCE)
endif()

project(tts_android_spike C CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

include(FetchContent)

# ---- onnxruntime 1.22.0 for Android: headers from the NuGet package, library for ${ANDROID_ABI} from the AAR ----
# The Gradle dependency com.microsoft.onnxruntime:onnxruntime-android:1.22.0 packages the same
# library into the APK. The hashes below were checked when this spike was written.
set(ORT_VERSION "1.22.0")
set(ORT_DIR "${CMAKE_BINARY_DIR}/onnxruntime")
set(ORT_AAR "${CMAKE_BINARY_DIR}/downloads/onnxruntime-android-${ORT_VERSION}.aar")
set(ORT_NUPKG "${CMAKE_BINARY_DIR}/downloads/microsoft.ml.onnxruntime.${ORT_VERSION}.nupkg")

file(DOWNLOAD
  "https://repo1.maven.org/maven2/com/microsoft/onnxruntime/onnxruntime-android/${ORT_VERSION}/onnxruntime-android-${ORT_VERSION}.aar"
  "${ORT_AAR}" TLS_VERIFY ON
  EXPECTED_HASH SHA256=04a4617a9c797cf49225595e45b5546081cb34c86ac817581141577d3b7dbfe2)
file(DOWNLOAD
  "https://api.nuget.org/v3-flatcontainer/microsoft.ml.onnxruntime/${ORT_VERSION}/microsoft.ml.onnxruntime.${ORT_VERSION}.nupkg"
  "${ORT_NUPKG}" TLS_VERIFY ON
  EXPECTED_HASH SHA256=d571e63a2329baacb713f441e65ad75284de354db6e1ac435fe4bebbb417986a)

file(ARCHIVE_EXTRACT INPUT "${ORT_AAR}" DESTINATION "${ORT_DIR}/aar"
  PATTERNS "jni/${ANDROID_ABI}/libonnxruntime.so")
file(ARCHIVE_EXTRACT INPUT "${ORT_NUPKG}" DESTINATION "${ORT_DIR}/nuget"
  PATTERNS "build/native/include/*")
file(COPY "${ORT_DIR}/nuget/build/native/include/" DESTINATION "${ORT_DIR}/include")
file(COPY "${ORT_DIR}/aar/jni/${ANDROID_ABI}/libonnxruntime.so" DESTINATION "${ORT_DIR}/lib")
set(ONNXRUNTIME_DIR "${ORT_DIR}")

# ---- piper1-gpl (libpiper), pinned. Patched at fetch time for the NDK. ----
FetchContent_Declare(
  piper
  GIT_REPOSITORY https://github.com/OHF-Voice/piper1-gpl.git
  GIT_TAG a95d40da48580e4052988dd1cdc87e6873ec6c8c   # 2026-11-30, GPL-3.0-or-later
  SOURCE_SUBDIR libpiper
  PATCH_COMMAND ${CMAKE_COMMAND} -DPIPER_ROOT=<SOURCE_DIR> -P ${CMAKE_CURRENT_SOURCE_DIR}/cmake/patch_piper.cmake
)
FetchContent_MakeAvailable(piper)

# espeak-ng's runtime data (phontab, intonation, dictionaries) is compiled by tools that run on the
# build host, and a cross build skips that step. So build the same pinned espeak-ng for the host once,
# reusing libpiper's already-patched source tree, and ship the data it compiles. The data files are
# little-endian like arm64, so they load on the phone unchanged.
include(ExternalProject)
set(ESPEAK_SRC "${CMAKE_BINARY_DIR}/espeak_ng/src/espeak_ng_external")
set(ESPEAK_HOST_INSTALL "${CMAKE_BINARY_DIR}/espeak_host-install")
ExternalProject_Add(espeak_host
  SOURCE_DIR "${ESPEAK_SRC}"
  BINARY_DIR "${CMAKE_BINARY_DIR}/espeak_host-build"
  DOWNLOAD_COMMAND ""
  UPDATE_COMMAND ""
  PATCH_COMMAND ""
  CMAKE_ARGS
    -DCMAKE_INSTALL_PREFIX=${ESPEAK_HOST_INSTALL}
    -DCMAKE_BUILD_TYPE=Release
    -DBUILD_SHARED_LIBS:BOOL=OFF
    -DCMAKE_POSITION_INDEPENDENT_CODE:BOOL=ON
    -DUSE_ASYNC:BOOL=OFF
    -DUSE_MBROLA:BOOL=OFF
    -DUSE_LIBSONIC:BOOL=OFF
    -DUSE_LIBPCAUDIO:BOOL=OFF
    -DUSE_KLATT:BOOL=OFF
    -DUSE_SPEECHPLAYER:BOOL=OFF
    -DEXTRA_cmn:BOOL=ON
    -DEXTRA_ru:BOOL=ON
    "-DCMAKE_C_FLAGS=-D_FILE_OFFSET_BITS=64 -DN_PATH_HOME=4096 -I${ESPEAK_SRC}/src/ucd-tools/src/include"
    "-DCMAKE_CXX_FLAGS=-D_FILE_OFFSET_BITS=64 -DN_PATH_HOME=4096 -I${ESPEAK_SRC}/src/ucd-tools/src/include"
  BUILD_BYPRODUCTS "${ESPEAK_HOST_INSTALL}/share/espeak-ng-data/phontab"
)
add_dependencies(espeak_host espeak_ng_external)

# espeak-ng data goes to the APK assets. Gradle passes the output folder in PIPER_ASSET_OUT.
if(NOT DEFINED PIPER_ASSET_OUT)
  set(PIPER_ASSET_OUT "${CMAKE_BINARY_DIR}/espeak-assets")
endif()
add_custom_target(piper_espeak_assets ALL
  COMMAND ${CMAKE_COMMAND} -E make_directory "${PIPER_ASSET_OUT}"
  COMMAND ${CMAKE_COMMAND} -E copy_directory
    "${ESPEAK_HOST_INSTALL}/share/espeak-ng-data"
    "${PIPER_ASSET_OUT}/espeak-ng-data"
  COMMENT "Copying the compiled espeak-ng-data to the APK assets")
add_dependencies(piper_espeak_assets espeak_host)

add_library(piper_jni SHARED piper_jni.cpp)
target_include_directories(piper_jni PRIVATE "${piper_SOURCE_DIR}/libpiper/include")
target_link_libraries(piper_jni PRIVATE piper log)
# AGP builds only the library targets, so the espeak data copy must hang off one of them.
add_dependencies(piper_jni piper_espeak_assets)
