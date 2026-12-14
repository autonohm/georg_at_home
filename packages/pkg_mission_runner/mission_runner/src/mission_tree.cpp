// Loads one XML file and reserves exclusive resources across parallel branches.
#include "mission_tree.hpp"

#include <algorithm>

#include <behaviortree_cpp/decorator_node.h>
#include <behaviortree_cpp/xml_parsing.h>

namespace mission_runner
{
namespace
{
constexpr int BASE = 1;
constexpr int SPEECH = 2;

int resources(const BT::TreeNode & node);

int children_resources(const BT::ControlNode & node)
{
  const bool parallel = node.registrationName() == "Parallel";
  if (parallel && (node.getInput<int>("success_count").value() != -1 ||
                   node.getInput<int>("failure_count").value() != 1))
  {
    throw BT::RuntimeError("Parallel requires success_count=-1 and failure_count=1");
  }
  int exclusive = 0;
  for (const auto * child : node.children())
  {
    const auto needed = resources(*child);
    if (parallel && (exclusive & needed))
    {
      throw BT::RuntimeError("Parallel branches share the base or speech resource at ",
                             node.fullPath());
    }
    exclusive |= needed;
  }
  return exclusive;
}

int resources(const BT::TreeNode & node)
{
  const auto & id = node.registrationName();
  if (id == "Sequence" || id == "Parallel")
  {
    return children_resources(dynamic_cast<const BT::ControlNode &>(node));
  }
  if (id == "SubTree")
  {
    return resources(*dynamic_cast<const BT::DecoratorNode &>(node).child());
  }
  if (node.config().input_ports.count("action_name"))
  {
    throw BT::RuntimeError("Task action endpoint is fixed: ", node.fullPath());
  }
  if (id == "NavigateToPlace") return BASE;
  if (id == "Speak") return SPEECH;
  if (id == "Wait") return 0;
  throw BT::RuntimeError("Unsupported mission node: ", id);
}
}  // namespace

BT::Tree load_tree(const BT::BehaviorTreeFactory & factory, const std::filesystem::path & file,
                   const std::string & tree_id, const std::string & run_id)
{
  BT::XMLParser parser(factory);
  parser.loadFromFile(file, false);
  auto blackboard = BT::Blackboard::create();
  blackboard->set("run_id", run_id);
  const auto ids = parser.registeredBehaviorTrees();
  if (std::find(ids.begin(), ids.end(), tree_id) == ids.end())
  {
    throw BT::RuntimeError("No matching tree ID in ", file.string());
  }
  auto tree = parser.instantiateTree(blackboard, tree_id);
  resources(*tree.rootNode());
  return tree;
}
}  // namespace mission_runner
