// Loads one mission and reserves exclusive resources across parallel branches.
#include "mission_tree.hpp"

#include <algorithm>

#include <behaviortree_cpp/contrib/json.hpp>
#include <behaviortree_cpp/decorator_node.h>
#include <behaviortree_cpp/xml_parsing.h>

namespace mission_runner
{
namespace
{
constexpr int BASE = 1;
constexpr int SPEECH = 2;
constexpr int ARMS = 4;
const std::map<std::string, int> LEAF_RESOURCES = {
  {"NavigateToPose", BASE}, {"Spin", BASE}, {"Speak", SPEECH}, {"Listen", SPEECH},
  {"Gesture", ARMS}, {"Pose", ARMS}};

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
      throw BT::RuntimeError("Parallel branches share the base, speech or arms at ",
                             node.fullPath());
    }
    exclusive |= needed;
  }
  return exclusive;
}

int resources(const BT::TreeNode & node)
{
  if (const auto * control = dynamic_cast<const BT::ControlNode *>(&node))
  {
    return children_resources(*control);
  }
  if (const auto * decorator = dynamic_cast<const BT::DecoratorNode *>(&node))
  {
    return resources(*decorator->child());
  }
  const auto & ports = node.config().input_ports;
  if (ports.count("action_name") || ports.count("service_name"))
  {
    throw BT::RuntimeError("Block endpoints are fixed: ", node.fullPath());
  }
  const auto found = LEAF_RESOURCES.find(node.registrationName());
  return found == LEAF_RESOURCES.end() ? 0 : found->second;
}
}  // namespace

Payload parse_payload(const std::string & json)
{
  const auto data = nlohmann::json::parse(json, nullptr, false);
  if (!data.is_object() || !data.contains("run_id") || !data["run_id"].is_string() ||
      data["run_id"].get<std::string>().empty())
  {
    throw BT::RuntimeError("payload needs a JSON object with run_id");
  }
  return {data["run_id"].get<std::string>(), data.value("request_id", "")};
}

BT::Tree load_tree(const BT::BehaviorTreeFactory & factory, const std::filesystem::path & palette,
                   const std::filesystem::path & mission, const std::string & tree_id)
{
  BT::XMLParser parser(factory);
  parser.loadFromFile(palette, false);
  parser.loadFromFile(mission, false);
  const auto ids = parser.registeredBehaviorTrees();
  if (std::find(ids.begin(), ids.end(), tree_id) == ids.end())
  {
    throw BT::RuntimeError("No tree ", tree_id, " in ", mission.string());
  }
  auto blackboard = BT::Blackboard::create();
  auto tree = parser.instantiateTree(blackboard, tree_id);
  resources(*tree.rootNode());
  return tree;
}
}  // namespace mission_runner
