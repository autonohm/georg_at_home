#pragma once

#include <behaviortree_cpp/loggers/abstract_logger.h>
#include <georg_task_manager_msgs/msg/task_event.hpp>
#include <rclcpp/rclcpp.hpp>

namespace mission_runner
{
/// Publishes start and end of every action block of a tree, for Lichtblick and the MCAP.
class TaskEvents : public BT::StatusChangeLogger
{
public:
  using Event = georg_task_manager_msgs::msg::TaskEvent;

  /// `base` carries mission, run and request ID; step, task, state and stamp are filled per block.
  TaskEvents(const BT::Tree & tree, rclcpp::Node & node,
             rclcpp::Publisher<Event>::SharedPtr publisher, Event base);

  void callback(BT::Duration timestamp, const BT::TreeNode & node, BT::NodeStatus prev_status,
                BT::NodeStatus status) override;
  void flush() override {}

private:
  void publish(const BT::TreeNode & block, uint8_t state);

  rclcpp::Node & node_;
  rclcpp::Publisher<Event>::SharedPtr publisher_;
  Event base_;
};
}  // namespace mission_runner
