cmake_minimum_required(VERSION 3.8)
project(georg_speech_msgs)

find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)

rosidl_generate_interfaces(${PROJECT_NAME}
  "action/Listen.action"
  "action/Speak.action"
)

ament_export_dependencies(rosidl_default_runtime)
ament_package()
