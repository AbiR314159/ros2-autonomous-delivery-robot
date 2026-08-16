cmake_minimum_required(VERSION 3.8)
project(delivery_robot_description)

find_package(ament_cmake REQUIRED)

install(
  DIRECTORY
    urdf
    launch
    config
    worlds
    meshes
    maps
  DESTINATION share/${PROJECT_NAME}
)

ament_package()
