cmake_minimum_required(VERSION 3.16)
project(mission_runner)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(ament_cmake REQUIRED)
find_package(behaviortree_cpp REQUIRED)
find_package(behaviortree_ros2 REQUIRED)
find_package(btcpp_ros2_interfaces REQUIRED)
find_package(georg_task_manager_msgs REQUIRED)
find_package(rclcpp REQUIRED)
find_package(rclcpp_action REQUIRED)

add_library(mission_tree src/mission_tree.cpp)
target_link_libraries(mission_tree PUBLIC behaviortree_cpp::behaviortree_cpp)
target_include_directories(mission_tree PUBLIC src)

add_executable(mission_runner src/mission_runner_node.cpp src/task_leaf.cpp)
target_link_libraries(mission_runner mission_tree)
ament_target_dependencies(mission_runner behaviortree_ros2 btcpp_ros2_interfaces
  georg_task_manager_msgs rclcpp rclcpp_action)

install(TARGETS mission_runner DESTINATION lib/${PROJECT_NAME})
install(DIRECTORY config launch DESTINATION share/${PROJECT_NAME})

if(BUILD_TESTING)
  find_package(ament_cmake_gtest REQUIRED)
  ament_add_gtest(test_mission_tree src/test_mission_tree.cpp)
  target_link_libraries(test_mission_tree mission_tree)
endif()
ament_package()
