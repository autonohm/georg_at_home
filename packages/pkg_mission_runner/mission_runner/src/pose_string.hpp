#pragma once

#include <cmath>

#include <behaviortree_cpp/basic_types.h>
#include <geometry_msgs/msg/pose_stamped.hpp>

namespace BT
{
/// Lets a mission write a pose as "x;y;yaw_deg" in the map frame, e.g. goal="2.9;1.35;-90".
template<>
inline geometry_msgs::msg::PoseStamped convertFromString(StringView text)
{
  const auto parts = splitString(text, ';');
  if (parts.size() != 3) throw RuntimeError("pose needs x;y;yaw_deg, got ", text);
  geometry_msgs::msg::PoseStamped pose;
  pose.header.frame_id = "map";
  pose.pose.position.x = convertFromString<double>(parts[0]);
  pose.pose.position.y = convertFromString<double>(parts[1]);
  const double half_yaw = convertFromString<double>(parts[2]) * M_PI / 360.0;
  pose.pose.orientation.z = std::sin(half_yaw);
  pose.pose.orientation.w = std::cos(half_yaw);
  return pose;
}
}  // namespace BT
