cmake_minimum_required(VERSION 3.10)
project(pib_facefollow_action)

find_package(ament_cmake REQUIRED)
find_package(ament_cmake_python REQUIRED)

find_package(rosidl_default_generators REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(std_msgs REQUIRED)

# Generate action interface
rosidl_generate_interfaces(${PROJECT_NAME}
  "action/PibFaceFollowInterface.action"
  DEPENDENCIES
    geometry_msgs
    std_msgs
)

# Install Python package under a separate name
ament_python_install_package(facefollow_modules
  PACKAGE_DIR modules
)

# Install executable ROS nodes
install(PROGRAMS
  modules/pib_facefollow_client.py
  modules/pib_facefollow_server.py
  DESTINATION lib/${PROJECT_NAME}
)

ament_export_dependencies(rosidl_default_runtime)

ament_package()
