#pragma once

#include <behaviortree_cpp/bt_factory.h>
#include <rclcpp/rclcpp.hpp>

namespace mission_runner
{
/// Register all mission blocks; each one talks to a fixed ROS action or service of Georg.
void register_blocks(BT::BehaviorTreeFactory & factory, const rclcpp::Node::SharedPtr & node);

void register_action_blocks(BT::BehaviorTreeFactory & factory, const rclcpp::Node::SharedPtr & node);
void register_service_blocks(BT::BehaviorTreeFactory & factory, const rclcpp::Node::SharedPtr & node);
void register_local_blocks(BT::BehaviorTreeFactory & factory, const rclcpp::Node::SharedPtr & node);
}  // namespace mission_runner
