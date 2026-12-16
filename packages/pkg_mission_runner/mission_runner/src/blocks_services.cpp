// Blocks around ROS services: camera models, scene description and places.
#include "blocks.hpp"
#include "pose_string.hpp"

#include <behaviortree_ros2/bt_service_node.hpp>
#include <datatypes/srv/start_model.hpp>
#include <datatypes/srv/stop_model.hpp>
#include <geometry_msgs/msg/pose_stamped.hpp>
#include <georg_perception_msgs/srv/describe_scene.hpp>
#include <georg_task_manager_msgs/srv/get_place_pose.hpp>

namespace mission_runner
{
namespace
{
using PoseStamped = geometry_msgs::msg::PoseStamped;
const char * const MODEL_OWNER = "Taskmanagement";  // pib-backend keeps a model while any owner needs it

/// Common failure handling for service blocks.
template<class Service>
class Block : public BT::RosServiceNode<Service>
{
public:
  using BT::RosServiceNode<Service>::RosServiceNode;

  BT::NodeStatus onFailure(BT::ServiceNodeErrorCode error) override
  {
    RCLCPP_WARN(this->logger(), "%s: %s", this->fullPath().c_str(), BT::toStr(error));
    return BT::NodeStatus::FAILURE;
  }
};

BT::NodeStatus to_status(bool ok)
{
  return ok ? BT::NodeStatus::SUCCESS : BT::NodeStatus::FAILURE;
}

class StartDetection : public Block<datatypes::srv::StartModel>
{
public:
  using Block::Block;
  static BT::PortsList providedPorts()
  {
    return {BT::InputPort<std::string>("model", "Camera model, e.g. yolov6n_coco_640x640"),
            BT::InputPort<int>("shaves", 0, "Camera compute units; 0 = model default")};
  }
  bool setRequest(Request::SharedPtr & request) override
  {
    request->owner = MODEL_OWNER;
    request->shaves = getInput<int>("shaves").value_or(0);
    return getInput("model", request->model_id).has_value();
  }
  BT::NodeStatus onResponseReceived(const Response::SharedPtr & response) override
  {
    return to_status(response->success);
  }
};

class StopDetection : public Block<datatypes::srv::StopModel>
{
public:
  using Block::Block;
  static BT::PortsList providedPorts()
  {
    return {BT::InputPort<std::string>("model", "Camera model to stop")};
  }
  bool setRequest(Request::SharedPtr & request) override
  {
    request->owner = MODEL_OWNER;
    return getInput("model", request->model_id).has_value();
  }
  BT::NodeStatus onResponseReceived(const Response::SharedPtr & response) override
  {
    return to_status(response->success);
  }
};

class DescribeScene : public Block<georg_perception_msgs::srv::DescribeScene>
{
public:
  using Block::Block;
  static BT::PortsList providedPorts()
  {
    return {BT::InputPort<std::string>("model", "yolov6n_coco_640x640", "Running camera model"),
            BT::OutputPort<std::string>("text", "Two sentences about what is seen")};
  }
  bool setRequest(Request::SharedPtr & request) override
  {
    return getInput("model", request->model_id).has_value();
  }
  BT::NodeStatus onResponseReceived(const Response::SharedPtr & response) override
  {
    setOutput("text", response->text);
    return to_status(response->success);
  }
};

class PlacePose : public Block<georg_task_manager_msgs::srv::GetPlacePose>
{
public:
  using Block::Block;
  static BT::PortsList providedPorts()
  {
    return {BT::InputPort<std::string>("place", "Place of the world map, e.g. Esstisch"),
            BT::OutputPort<PoseStamped>("goal", "Goal at the place, facing the way there"),
            BT::OutputPort<double>("turn_rad", "Turn after arrival to face the furniture")};
  }
  bool setRequest(Request::SharedPtr & request) override
  {
    return getInput("place", request->place).has_value();
  }
  BT::NodeStatus onResponseReceived(const Response::SharedPtr & response) override
  {
    if (!response->found)
    {
      RCLCPP_WARN(logger(), "%s: %s", fullPath().c_str(), response->reason.c_str());
      return BT::NodeStatus::FAILURE;
    }
    setOutput("goal", response->goal);
    setOutput("turn_rad", response->turn_rad);
    return BT::NodeStatus::SUCCESS;
  }
};

template<class T>
void add(BT::BehaviorTreeFactory & factory, const rclcpp::Node::SharedPtr & node,
         const std::string & id, const std::string & service, int timeout_s)
{
  BT::RosNodeParams params(node, service);
  params.server_timeout = std::chrono::seconds(timeout_s);
  params.wait_for_server_timeout = std::chrono::seconds(1);
  factory.registerNodeType<T>(id, params);
}
}  // namespace

void register_service_blocks(BT::BehaviorTreeFactory & factory, const rclcpp::Node::SharedPtr & node)
{
  // loading a model onto the camera takes a while; absolute names are pib-backend's
  add<StartDetection>(factory, node, "StartDetection", "/start_model", 60);
  add<StopDetection>(factory, node, "StopDetection", "/stop_model", 60);
  add<DescribeScene>(factory, node, "DescribeScene", "perception/describe_scene", 2);
  add<PlacePose>(factory, node, "PlacePose", "places/get_pose", 2);
}
}  // namespace mission_runner
