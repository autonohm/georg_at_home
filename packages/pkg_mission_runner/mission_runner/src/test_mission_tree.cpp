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
    factory.registerNodeType<Running>("NavigateToPlace", &active, &halted);
    factory.registerSimpleAction("Speak", [this](BT::TreeNode &) {
      second_block_started = true;
      return speech_succeeds ? BT::NodeStatus::SUCCESS : BT::NodeStatus::FAILURE;
    });
    factory.registerNodeType<Running>("Wait", &active, &halted);
  }

  void TearDown() override { std::filesystem::remove(file); }

  BT::Tree load(const std::string & nodes)
  {
    std::ofstream(file) << "<root BTCPP_format=\"4\"><BehaviorTree ID=\"example\">"
      << nodes << "</BehaviorTree></root>";
    return mission_runner::load_tree(factory, file, "example", "run");
  }
};

TEST_F(MissionTreeTest, ParallelBlocksOverlapAndWaitForTheFirstBlock)
{
  auto tree = load(
    "<Sequence><Parallel><NavigateToPlace/><Wait/></Parallel>"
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
  auto original = load("<NavigateToPlace/>");
  auto changed = load("<Speak/>");
  EXPECT_EQ(original.tickExactlyOnce(), BT::NodeStatus::RUNNING);
  EXPECT_EQ(changed.tickExactlyOnce(), BT::NodeStatus::SUCCESS);
  original.haltTree();
}

TEST_F(MissionTreeTest, RejectsSharedResourceAcrossParallelBranches)
{
  EXPECT_THROW(load("<Parallel><Sequence><NavigateToPlace/></Sequence>"
                    "<NavigateToPlace/></Parallel>"), BT::RuntimeError);
}

TEST_F(MissionTreeTest, RejectsConflictsAcrossSubtrees)
{
  std::ofstream(file) << R"(
    <root BTCPP_format="4" main_tree_to_execute="example">
      <BehaviorTree ID="example">
        <Parallel><SubTree ID="child"/><NavigateToPlace/></Parallel>
      </BehaviorTree>
      <BehaviorTree ID="child"><NavigateToPlace/></BehaviorTree>
    </root>)";
  EXPECT_THROW(mission_runner::load_tree(factory, file, "example", "run"), BT::RuntimeError);
}

TEST_F(MissionTreeTest, RejectsInvalidXmlAndUnsupportedNodes)
{
  EXPECT_THROW(load("<Sequence>"), std::exception);
  EXPECT_THROW(load("<AlwaysSuccess/>"), BT::RuntimeError);
}
}  // namespace
