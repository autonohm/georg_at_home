cmake_minimum_required(VERSION 3.16)
project(mission_runner)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(ament_cmake REQUIRED)
find_package(behaviortree_cpp REQUIRED)
find_package(behaviortree_ros2 REQUIRED)
find_package(btcpp_ros2_interfaces REQUIRED)
find_package(datatypes REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(georg_gesture_msgs REQUIRED)
find_package(georg_perception_msgs REQUIRED)
find_package(georg_speech_msgs REQUIRED)
find_package(georg_task_manager_msgs REQUIRED)
find_package(nav2_msgs REQUIRED)
find_package(rclcpp REQUIRED)
find_package(rclcpp_action REQUIRED)
find_package(std_msgs REQUIRED)

add_library(mission_tree src/mission_tree.cpp src/text_rules.cpp)
target_link_libraries(mission_tree PUBLIC behaviortree_cpp::behaviortree_cpp)
target_include_directories(mission_tree PUBLIC src)

add_executable(mission_runner src/mission_runner_node.cpp src/blocks_actions.cpp
  src/blocks_services.cpp src/blocks_local.cpp src/task_events.cpp)
target_link_libraries(mission_runner mission_tree)
ament_target_dependencies(mission_runner behaviortree_ros2 btcpp_ros2_interfaces datatypes
  geometry_msgs georg_gesture_msgs georg_perception_msgs georg_speech_msgs
  georg_task_manager_msgs nav2_msgs rclcpp rclcpp_action std_msgs)

install(TARGETS mission_runner DESTINATION lib/${PROJECT_NAME})
install(DIRECTORY config launch DESTINATION share/${PROJECT_NAME})

if(BUILD_TESTING)
  find_package(ament_cmake_gtest REQUIRED)
  ament_add_gtest(test_mission_tree src/test_mission_tree.cpp src/test_text_rules.cpp)
  target_link_libraries(test_mission_tree mission_tree)
  ament_add_gtest(test_shipped_missions src/test_shipped_missions.cpp src/blocks_actions.cpp
    src/blocks_services.cpp src/blocks_local.cpp)
  target_link_libraries(test_shipped_missions mission_tree)
  ament_target_dependencies(test_shipped_missions behaviortree_ros2 datatypes geometry_msgs
    georg_gesture_msgs georg_perception_msgs georg_speech_msgs georg_task_manager_msgs nav2_msgs
    rclcpp rclcpp_action)
  target_compile_definitions(test_shipped_missions PRIVATE
    MISSION_RUNNER_CONFIG_DIR="${CMAKE_CURRENT_SOURCE_DIR}/config")
endif()
ament_package()
