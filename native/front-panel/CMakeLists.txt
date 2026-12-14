cmake_minimum_required(VERSION 3.24)
project(SolarisCDEFrontPanel LANGUAGES CXX)

find_package(Qt6 REQUIRED COMPONENTS Core Qml)

add_library(solariscdeactivity MODULE systemactivity.cpp)
set_target_properties(solariscdeactivity PROPERTIES AUTOMOC ON)
target_link_libraries(solariscdeactivity PRIVATE Qt6::Core Qt6::Qml)
target_compile_features(solariscdeactivity PRIVATE cxx_std_17)
