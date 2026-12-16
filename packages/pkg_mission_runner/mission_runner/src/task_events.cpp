// Turns BehaviorTree.CPP status changes of action blocks into TaskEvent messages.
#include "task_events.hpp"

namespace mission_runner
{
TaskEvents::TaskEvents(const BT::Tree & tree, rclcpp::Node & node,
                       rclcpp::Publisher<Event>::SharedPtr publisher, Event base)
: StatusChangeLogger(tree.rootNode()), node_(node), publisher_(std::move(publisher)),
  base_(std::move(base))
{
}

void TaskEvents::callback(BT::Duration, const BT::TreeNode & node, BT::NodeStatus prev_status,
                          BT::NodeStatus status)
{
  if (node.type() != BT::NodeType::ACTION) return;
  if (prev_status == BT::NodeStatus::IDLE && status != BT::NodeStatus::IDLE)
  {
    publish(node, Event::STARTED);
  }
  if (status == BT::NodeStatus::SUCCESS) publish(node, Event::SUCCEEDED);
  if (status == BT::NodeStatus::FAILURE) publish(node, Event::FAILED);
  if (prev_status == BT::NodeStatus::RUNNING && status == BT::NodeStatus::IDLE)
  {
    publish(node, Event::CANCELED);  // halted by its parent or a cancel
  }
}

void TaskEvents::publish(const BT::TreeNode & block, uint8_t state)
{
  auto event = base_;
  // the UID keeps two blocks with the same name apart
  event.step_id = block.fullPath() + "#" + std::to_string(block.UID());
  event.task = block.registrationName() + "(" + block.name() + ")";
  event.state = state;
  event.stamp = node_.now();
  publisher_->publish(event);
}
}  // namespace mission_runner
