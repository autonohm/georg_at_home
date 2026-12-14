#pragma once

#include <filesystem>
#include <string>

#include <behaviortree_cpp/bt_factory.h>

namespace mission_runner
{
/// Load and validate a fresh XML snapshot for one run.
BT::Tree load_tree(const BT::BehaviorTreeFactory & factory, const std::filesystem::path & file,
                   const std::string & tree_id, const std::string & run_id);
}
