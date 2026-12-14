#pragma once

#include <behaviortree_ros2/bt_action_node.hpp>
#include <georg_task_manager_msgs/action/run_task.hpp>

namespace mission_runner
{
/// Register the mission palette backed by the task manager's RunTask Action.
void register_tasks(BT::BehaviorTreeFactory & factory, const BT::RosNodeParams & params);
}
