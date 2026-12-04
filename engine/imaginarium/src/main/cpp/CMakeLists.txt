cmake_minimum_required(VERSION 3.22.1)
project(imaginarium LANGUAGES CXX)

add_library(imaginarium SHARED imaginarium_jni.cpp)
target_link_libraries(imaginarium log)
