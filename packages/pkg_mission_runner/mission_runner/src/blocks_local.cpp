// Blocks without ROS calls: waiting on the node clock and the dialog text rules.
#include "blocks.hpp"
#include "text_rules.hpp"

namespace mission_runner
{
namespace
{
/// Waits on the node clock, so it follows sim time (BT's Sleep uses the wall clock).
class Wait : public BT::StatefulActionNode
{
public:
  Wait(const std::string & name, const BT::NodeConfig & config, rclcpp::Node::SharedPtr node)
  : StatefulActionNode(name, config), node_(std::move(node)) {}

  static BT::PortsList providedPorts()
  {
    return {BT::InputPort<double>("seconds", "Duration in seconds of ROS time")};
  }

  BT::NodeStatus onStart() override
  {
    const auto seconds = getInput<double>("seconds");
    if (!seconds || !std::isfinite(seconds.value()) || seconds.value() < 0)
    {
      return BT::NodeStatus::FAILURE;
    }
    end_ = node_->now() + rclcpp::Duration::from_seconds(seconds.value());
    return onRunning();
  }

  BT::NodeStatus onRunning() override
  {
    return node_->now() >= end_ ? BT::NodeStatus::SUCCESS : BT::NodeStatus::RUNNING;
  }

  void onHalted() override {}

private:
  rclcpp::Node::SharedPtr node_;
  rclcpp::Time end_;
};

class HeardWords : public BT::ConditionNode
{
public:
  using ConditionNode::ConditionNode;
  static BT::PortsList providedPorts()
  {
    return {BT::InputPort<std::string>("text", "What was heard (from Listen)"),
            BT::InputPort<std::string>("words", "Words that must all occur, e.g. yes go"),
            BT::InputPort<int>("max_words", 0, "Longest accepted answer; 0 = any")};
  }
  BT::NodeStatus tick() override
  {
    const bool heard = heard_words(getInput<std::string>("text").value_or(""),
                                   getInput<std::string>("words").value_or(""),
                                   getInput<int>("max_words").value_or(0));
    return heard ? BT::NodeStatus::SUCCESS : BT::NodeStatus::FAILURE;
  }
};

class ExtractName : public BT::SyncActionNode
{
public:
  using SyncActionNode::SyncActionNode;
  static BT::PortsList providedPorts()
  {
    return {BT::InputPort<std::string>("text", "Answer to: what's your name?"),
            BT::OutputPort<std::string>("person", "The name; empty if none was found")};
  }
  BT::NodeStatus tick() override
  {
    setOutput("person", extract_name(getInput<std::string>("text").value_or("")));
    return BT::NodeStatus::SUCCESS;
  }
};
}  // namespace

void register_local_blocks(BT::BehaviorTreeFactory & factory, const rclcpp::Node::SharedPtr & node)
{
  factory.registerNodeType<Wait>("Wait", node);
  factory.registerNodeType<HeardWords>("HeardWords");
  factory.registerNodeType<ExtractName>("ExtractName");
}

void register_blocks(BT::BehaviorTreeFactory & factory, const rclcpp::Node::SharedPtr & node)
{
  register_action_blocks(factory, node);
  register_service_blocks(factory, node);
  register_local_blocks(factory, node);
}
}  // namespace mission_runner
