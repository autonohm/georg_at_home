// Maps the three mission leaf types to typed RunTask action goals.
#include "task_leaf.hpp"

namespace mission_runner
{
namespace
{
using Task = georg_task_manager_msgs::action::RunTask;
using Goal = Task::Goal;

template<uint8_t Type>
class TaskLeaf : public BT::RosActionNode<Task>
{
public:
  using BT::RosActionNode<Task>::RosActionNode;

  static BT::PortsList providedPorts()
  {
    if constexpr (Type == Goal::NAVIGATE_TO_PLACE) return {BT::InputPort<std::string>("place")};
    if constexpr (Type == Goal::SPEAK) return {BT::InputPort<std::string>("text")};
    return {BT::InputPort<double>("seconds")};
  }

  bool setGoal(Goal & goal) override
  {
    goal.run_id = config().blackboard->rootBlackboard()->get<std::string>("run_id");
    goal.step_id = fullPath() + "#" + std::to_string(UID());
    goal.task_type = Type;
    if constexpr (Type == Goal::NAVIGATE_TO_PLACE) return getInput("place", goal.place).has_value();
    if constexpr (Type == Goal::SPEAK) return getInput("text", goal.text).has_value();
    return getInput("seconds", goal.seconds).has_value();
  }

  BT::NodeStatus onResultReceived(const WrappedResult & result) override
  {
    if (result.code == rclcpp_action::ResultCode::SUCCEEDED) return BT::NodeStatus::SUCCESS;
    return BT::NodeStatus::FAILURE;
  }

  BT::NodeStatus onFailure(BT::ActionNodeErrorCode error) override
  {
    RCLCPP_WARN(logger(), "%s: %s", fullPath().c_str(), BT::toStr(error));
    return BT::NodeStatus::FAILURE;
  }
};
}  // namespace

void register_tasks(BT::BehaviorTreeFactory & factory, const BT::RosNodeParams & params)
{
  factory.registerNodeType<TaskLeaf<Goal::NAVIGATE_TO_PLACE>>("NavigateToPlace", params);
  factory.registerNodeType<TaskLeaf<Goal::SPEAK>>("Speak", params);
  factory.registerNodeType<TaskLeaf<Goal::WAIT>>("Wait", params);
}
}  // namespace mission_runner
