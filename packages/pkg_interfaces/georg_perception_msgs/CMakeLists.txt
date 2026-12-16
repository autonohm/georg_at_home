cmake_minimum_required(VERSION 3.8)
project(georg_perception_msgs)

find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)
find_package(vision_msgs REQUIRED)

rosidl_generate_interfaces(${PROJECT_NAME}
  "srv/Detect.srv"
  "srv/ListObjects.srv"
  "srv/DescribeScene.srv"
  "action/LocateObject.action"
  DEPENDENCIES vision_msgs
)

ament_export_dependencies(rosidl_default_runtime)
ament_package()
