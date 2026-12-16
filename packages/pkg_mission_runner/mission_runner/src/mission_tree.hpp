#pragma once

#include <filesystem>
#include <string>

#include <behaviortree_cpp/bt_factory.h>

namespace mission_runner
{
/// What the task manager sends in ExecuteTree's payload (JSON).
struct Payload
{
  std::string run_id;
  std::string request_id;  ///< parent RAI request, empty for a mission of its own
};

/// Parse the payload; throws BT::RuntimeError without run_id.
Payload parse_payload(const std::string & json);

/// Load the palette (SubTrees such as DriveTo) and one mission file, freshly for one run.
/// Checks that parallel branches never share the base, the speech or the arms.
BT::Tree load_tree(const BT::BehaviorTreeFactory & factory, const std::filesystem::path & palette,
                   const std::filesystem::path & mission, const std::string & tree_id);
}  // namespace mission_runner
