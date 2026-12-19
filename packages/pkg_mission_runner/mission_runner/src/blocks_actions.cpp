// Blocks around ROS actions: speech, listening, gestures, named poses, Nav2 driving and turning.
#include "blocks.hpp"
#include "pose_string.hpp"

#include <behaviortree_ros2/bt_action_node.hpp>
#include <geometry_msgs/msg/pose_stamped.hpp>
#include <georg_gesture_msgs/action/pib_gestures_interface.hpp>
#include <georg_gesture_msgs/action/pib_pose.hpp>
#include <georg_speech_msgs/action/listen.hpp>
#include <georg_speech_msgs/action/speak.hpp>
#include <nav2_msgs/action/navigate_to_pose.hpp>
#include <nav2_msgs/action/spin.hpp>

namespace mission_runner
{
namespace
{
using PoseStamped = geometry_msgs::msg::PoseStamped;

/// Common result and failure handling: SUCCESS only when the server reports success.
template<class Action>
class Block : public BT::RosActionNode<Action>
{
public:
  using BT::RosActionNode<Action>::RosActionNode;
  using Result = typename BT::RosActionNode<Action>::WrappedResult;

  BT::NodeStatus onResultReceived(const Result & result) override
  {
    return result.code == rclcpp_action::ResultCode::SUCCEEDED && succeeded(*result.result) ?
      BT::NodeStatus::SUCCESS : BT::NodeStatus::FAILURE;
  }

  BT::NodeStatus onFailure(BT::ActionNodeErrorCode error) override
  {
    RCLCPP_WARN(this->logger(), "%s: %s", this->fullPath().c_str(), BT::toStr(error));
    return BT::NodeStatus::FAILURE;
  }

protected:
  virtual bool succeeded(const typename Action::Result &) { return true; }
};

class Speak : public Block<georg_speech_msgs::action::Speak>
{
public:
  using Block::Block;
  static BT::PortsList providedPorts()
  {
    return {BT::InputPort<std::string>("text", "What Georg says"),
            BT::InputPort<std::string>("language", "", "e.g. de; empty = bridge default")};
  }
  bool setGoal(Goal & goal) override
  {
    goal.language = getInput<std::string>("language").value_or("");
    return getInput("text", goal.text).has_value() && !goal.text.empty();
  }
  bool succeeded(const georg_speech_msgs::action::Speak::Result & result) override
  {
    return result.success;
  }
};

class Listen : public Block<georg_speech_msgs::action::Listen>
{
public:
  using Block::Block;
  static BT::PortsList providedPorts()
  {
    return {BT::InputPort<double>("wait_s", 8.0, "Seconds to wait for someone to speak"),
            BT::OutputPort<std::string>("text", "What was heard; empty if nothing")};
  }
  bool setGoal(Goal & goal) override
  {
    goal.mode = Goal::MODE_SPEECH;
    goal.timeout_sec = static_cast<float>(getInput<double>("wait_s").value_or(8.0));
    setOutput("text", std::string());
    return true;
  }
  bool succeeded(const georg_speech_msgs::action::Listen::Result & result) override
  {
    setOutput("text", result.transcript);
    return true;
  }
};

class Gesture : public Block<georg_gesture_msgs::action::PibGesturesInterface>
{
public:
  using Block::Block;
  // "none" for a side, mode or hand the gesture lacks: the gesture server rejects ""
  static BT::PortsList providedPorts()
  {
    return {BT::InputPort<std::string>("gesture", "e.g. greet_person, look_at, go_rest"),
            BT::InputPort<std::string>("side", "none", "left or right"),
            BT::InputPort<std::string>("mode", "none", "e.g. wave, arms_down"),
            BT::InputPort<std::string>("hand", "none", "e.g. open_hand"),
            BT::InputPort<std::string>("target_mm", "", "x;y;z in the camera frame [mm]")};
  }
  bool setGoal(Goal & goal) override
  {
    goal.pib_side = getInput<std::string>("side").value_or("none");
    goal.pib_mode = getInput<std::string>("mode").value_or("none");
    goal.pib_hand = getInput<std::string>("hand").value_or("none");
    const auto target = getInput<std::string>("target_mm").value_or("");
    if (!target.empty())
    {
      const auto parts = BT::splitString(target, ';');
      if (parts.size() != 3) return false;
      goal.has_input_vector = true;
      goal.input_vector.x = BT::convertFromString<double>(parts[0]);
      goal.input_vector.y = BT::convertFromString<double>(parts[1]);
      goal.input_vector.z = BT::convertFromString<double>(parts[2]);
    }
    return getInput("gesture", goal.pib_gesture).has_value();
  }
  // pib_gestures_server reports success as 0
  bool succeeded(const georg_gesture_msgs::action::PibGesturesInterface::Result & result) override
  {
    return result.success == 0;
  }
};

// Named pose or sequence of pkg_pib_model/config/pib_poses.yaml: fake motors in sim, on the robot
// pib_bridge through the pkg_safety gate
class Pose : public Block<georg_gesture_msgs::action::PibPose>
{
public:
  using Block::Block;
  static BT::PortsList providedPorts()
  {
    return {BT::InputPort<std::string>("pose", "e.g. winken, begruessen, zeigen, umschauen")};
  }
  bool setGoal(Goal & goal) override { return getInput("pose", goal.pose).has_value(); }
  bool succeeded(const georg_gesture_msgs::action::PibPose::Result & result) override
  {
    return result.success;
  }
};

class NavigateToPose : public Block<nav2_msgs::action::NavigateToPose>
{
public:
  using Block::Block;
  static BT::PortsList providedPorts()
  {
    return {BT::InputPort<PoseStamped>("goal", "Goal in the map frame (from PlacePose)")};
  }
  bool setGoal(Goal & goal) override { return getInput("goal", goal.pose).has_value(); }
};

class Spin : public Block<nav2_msgs::action::Spin>
{
public:
  using Block::Block;
  static BT::PortsList providedPorts()
  {
    return {BT::InputPort<double>("angle_rad", "Turn on the spot, counterclockwise positive"),
            BT::InputPort<double>("time_allowance_s", 30.0, "Nav2 gives up after this")};
  }
  bool setGoal(Goal & goal) override
  {
    goal.time_allowance = rclcpp::Duration::from_seconds(
      getInput<double>("time_allowance_s").value_or(30.0));
    const auto angle = getInput<double>("angle_rad");
    goal.target_yaw = static_cast<float>(angle.value_or(0.0));
    return angle.has_value();
  }
  bool succeeded(const nav2_msgs::action::Spin::Result & result) override
  {
    return result.error_code == nav2_msgs::action::Spin::Result::NONE;
  }
};

template<class T>
void add(BT::BehaviorTreeFactory & factory, const rclcpp::Node::SharedPtr & node,
         const std::string & id, const std::string & action)
{
  BT::RosNodeParams params(node, action);
  params.server_timeout = std::chrono::seconds(2);
  params.wait_for_server_timeout = std::chrono::seconds(1);
  factory.registerNodeType<T>(id, params);
}
}  // namespace

void register_action_blocks(BT::BehaviorTreeFactory & factory, const rclcpp::Node::SharedPtr & node)
{
  add<Speak>(factory, node, "Speak", "speech/speak");
  add<Listen>(factory, node, "Listen", "audio/listen");
  add<Gesture>(factory, node, "Gesture", "pib_gestures_interface");
  add<Pose>(factory, node, "Pose", "pib/pose");
  add<NavigateToPose>(factory, node, "NavigateToPose", "navigate_to_pose");
  add<Spin>(factory, node, "Spin", "spin");
}
}  // namespace mission_runner
