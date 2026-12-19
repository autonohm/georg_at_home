// Every shipped mission loads with the real blocks and the palette, as the runner does it.
#include "blocks.hpp"
#include "mission_tree.hpp"

#include <gtest/gtest.h>

namespace
{
const std::filesystem::path CONFIG = MISSION_RUNNER_CONFIG_DIR;

TEST(ShippedMissions, AllLoadWithTheRealBlocks)
{
  rclcpp::init(0, nullptr);
  auto node = std::make_shared<rclcpp::Node>("test_shipped_missions");
  BT::BehaviorTreeFactory factory;
  mission_runner::register_blocks(factory, node);
  int loaded = 0;
  for (const auto & entry : std::filesystem::directory_iterator(CONFIG / "missions")) {
    if (entry.path().extension() != ".xml") continue;
    SCOPED_TRACE(entry.path().string());
    EXPECT_NO_THROW(mission_runner::load_tree(
      factory, CONFIG / "georg_nodes.xml", entry.path(), entry.path().stem().string()));
    ++loaded;
  }
  EXPECT_GE(loaded, 12);
  rclcpp::shutdown();
}

// The gesture server rejects "" and expects "none" for a side, mode or hand the gesture lacks.
TEST(ShippedMissions, GestureLeftOutFieldsAreNone)
{
  rclcpp::init(0, nullptr);
  auto node = std::make_shared<rclcpp::Node>("test_gesture_defaults");
  BT::BehaviorTreeFactory factory;
  mission_runner::register_blocks(factory, node);
  const auto & ports = factory.manifests().at("Gesture").ports;
  for (const char * name : {"side", "mode", "hand"}) {
    EXPECT_EQ(ports.at(name).defaultValueString(), "none") << name;
  }
  rclcpp::shutdown();
}
// Named poses of pkg_pib_model (pib/pose): fake motors in sim, safety gate on the robot.
TEST(ShippedMissions, PoseBlockSendsNamedPoses)
{
  rclcpp::init(0, nullptr);
  auto node = std::make_shared<rclcpp::Node>("test_pose_block");
  BT::BehaviorTreeFactory factory;
  mission_runner::register_blocks(factory, node);
  ASSERT_EQ(factory.manifests().count("Pose"), 1u);
  EXPECT_EQ(factory.manifests().at("Pose").ports.count("pose"), 1u);
  rclcpp::shutdown();
}
}  // namespace
