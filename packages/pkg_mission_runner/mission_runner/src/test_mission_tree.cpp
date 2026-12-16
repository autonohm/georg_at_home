#include "mission_tree.hpp"

#include <fstream>
#include <gtest/gtest.h>
#include <unistd.h>

namespace
{
class Running : public BT::StatefulActionNode
{
public:
  Running(const std::string & name, const BT::NodeConfig & config, int * active, int * halted)
  : StatefulActionNode(name, config), active_(active), halted_(halted) {}

  static BT::PortsList providedPorts() { return {}; }

  BT::NodeStatus onStart() override
  {
    ++*active_;
    return BT::NodeStatus::RUNNING;
  }

  BT::NodeStatus onRunning() override { return BT::NodeStatus::RUNNING; }
  void onHalted() override { ++*halted_; }

private:
  int * active_;
  int * halted_;
};

class MissionTreeTest : public testing::Test
{
protected:
  std::filesystem::path file = std::filesystem::temp_directory_path() /
    ("georg_mission_tree_" + std::to_string(getpid()) + ".xml");
  BT::BehaviorTreeFactory factory;
  int active = 0;
  int halted = 0;
  bool second_block_started = false;
  bool speech_succeeds = true;

  void SetUp() override
  {
    factory.registerNodeType<Running>("NavigateToPose", &active, &halted);
    factory.registerSimpleAction("Speak", [this](BT::TreeNode &) {
      second_block_started = true;
      return speech_succeeds ? BT::NodeStatus::SUCCESS : BT::NodeStatus::FAILURE;
    });
    factory.registerNodeType<Running>("Wait", &active, &halted);
  }

  std::filesystem::path palette = std::filesystem::temp_directory_path() /
    ("georg_palette_" + std::to_string(getpid()) + ".xml");

  void TearDown() override
  {
    std::filesystem::remove(file);
    std::filesystem::remove(palette);
  }

  void write_palette(const std::string & trees)
  {
    std::ofstream(palette) << "<root BTCPP_format=\"4\">" << trees << "</root>";
  }

  BT::Tree load(const std::string & nodes)
  {
    write_palette("");
    std::ofstream(file) << "<root BTCPP_format=\"4\"><BehaviorTree ID=\"example\">"
      << nodes << "</BehaviorTree></root>";
    return mission_runner::load_tree(factory, palette, file, "example");
  }
};

TEST_F(MissionTreeTest, ParallelBlocksOverlapAndWaitForTheFirstBlock)
{
  auto tree = load(
    "<Sequence><Parallel><NavigateToPose/><Wait/></Parallel>"
    "<Parallel><Speak/><Wait/></Parallel></Sequence>");
  EXPECT_EQ(tree.tickExactlyOnce(), BT::NodeStatus::RUNNING);
  EXPECT_EQ(active, 2);
  EXPECT_FALSE(second_block_started);
  tree.haltTree();
  EXPECT_EQ(halted, 2);
}

TEST_F(MissionTreeTest, FailureHaltsTheOtherBranch)
{
  speech_succeeds = false;
  auto tree = load("<Parallel><Wait/><Speak/></Parallel>");
  EXPECT_EQ(tree.tickExactlyOnce(), BT::NodeStatus::FAILURE);
  EXPECT_EQ(halted, 1);
}

TEST_F(MissionTreeTest, ReloadsWithoutReplacingFactoryOrActiveTree)
{
  auto original = load("<NavigateToPose/>");
  auto changed = load("<Speak/>");
  EXPECT_EQ(original.tickExactlyOnce(), BT::NodeStatus::RUNNING);
  EXPECT_EQ(changed.tickExactlyOnce(), BT::NodeStatus::SUCCESS);
  original.haltTree();
}

TEST_F(MissionTreeTest, RejectsSharedResourceAcrossParallelBranches)
{
  EXPECT_THROW(load("<Parallel><Sequence><NavigateToPose/></Sequence>"
                    "<NavigateToPose/></Parallel>"), BT::RuntimeError);
}

TEST_F(MissionTreeTest, RejectsConflictsAcrossSubtrees)
{
  std::ofstream(file) << R"(
    <root BTCPP_format="4" main_tree_to_execute="example">
      <BehaviorTree ID="example">
        <Parallel><SubTree ID="child"/><NavigateToPose/></Parallel>
      </BehaviorTree>
      <BehaviorTree ID="child"><NavigateToPose/></BehaviorTree>
    </root>)";
  write_palette("");
  EXPECT_THROW(mission_runner::load_tree(factory, palette, file, "example"),
               BT::RuntimeError);
}

TEST_F(MissionTreeTest, MissionsUsePaletteSubtrees)
{
  write_palette(R"(<BehaviorTree ID="Go"><NavigateToPose/></BehaviorTree>)");
  std::ofstream(file) << R"(<root BTCPP_format="4"><BehaviorTree ID="example">
    <Sequence><SubTree ID="Go"/><Speak/></Sequence></BehaviorTree></root>)";
  auto tree = mission_runner::load_tree(factory, palette, file, "example");
  EXPECT_EQ(tree.tickExactlyOnce(), BT::NodeStatus::RUNNING);
  EXPECT_EQ(active, 1);
  tree.haltTree();
  std::ofstream(file) << R"(<root BTCPP_format="4"><BehaviorTree ID="example">
    <Parallel><SubTree ID="Go"/><NavigateToPose/></Parallel></BehaviorTree></root>)";
  EXPECT_THROW(mission_runner::load_tree(factory, palette, file, "example"),
               BT::RuntimeError);
}

TEST(Payload, NeedsRunId)
{
  const auto payload = mission_runner::parse_payload(R"({"run_id": "r1", "request_id": "q"})");
  EXPECT_EQ(payload.run_id, "r1");
  EXPECT_EQ(payload.request_id, "q");
  EXPECT_EQ(mission_runner::parse_payload(R"({"run_id": "r2"})").request_id, "");
  EXPECT_THROW(mission_runner::parse_payload("run"), BT::RuntimeError);
  EXPECT_THROW(mission_runner::parse_payload(R"({"run_id": ""})"), BT::RuntimeError);
}

TEST_F(MissionTreeTest, RejectsInvalidXmlAndUnknownBlocks)
{
  EXPECT_THROW(load("<Sequence>"), std::exception);
  EXPECT_THROW(load("<Teleport/>"), std::exception);
}

class Endpoint : public BT::SyncActionNode
{
public:
  using SyncActionNode::SyncActionNode;
  static BT::PortsList providedPorts() { return {BT::InputPort<std::string>("action_name")}; }
  BT::NodeStatus tick() override { return BT::NodeStatus::SUCCESS; }
};

TEST_F(MissionTreeTest, RejectsChangedBlockEndpoints)
{
  factory.registerNodeType<Endpoint>("Endpoint");
  EXPECT_NO_THROW(load("<Endpoint/>"));
  EXPECT_THROW(load("<Endpoint action_name=\"cmd_vel\"/>"), BT::RuntimeError);
}
}  // namespace
