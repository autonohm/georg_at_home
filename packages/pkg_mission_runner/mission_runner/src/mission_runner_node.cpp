// Receives ROS goals and owns a worker for BehaviorTree.CPP ticks and halts.
#include "mission_tree.hpp"
#include "task_leaf.hpp"

#include <atomic>
#include <csignal>
#include <condition_variable>
#include <mutex>
#include <regex>
#include <thread>

#include <btcpp_ros2_interfaces/action/execute_tree.hpp>

namespace
{
using ExecuteTree = btcpp_ros2_interfaces::action::ExecuteTree;
using TreeGoal = rclcpp_action::ServerGoalHandle<ExecuteTree>;
using namespace std::chrono_literals;

volatile std::sig_atomic_t stop_signal = 0;

void on_signal(int) { stop_signal = 1; }

class MissionRunner : public rclcpp::Node
{
public:
  MissionRunner() : Node("mission_runner"),
    missions_dir_(declare_parameter<std::string>("missions_dir", "/missions")),
    tick_period_(rclcpp::Duration::from_seconds(declare_parameter("tick_period_s", 0.02))),
    task_timeout_(static_cast<int>(1000.0 * declare_parameter("task_server_timeout_s", 0.5)))
  {
    server_ = rclcpp_action::create_server<ExecuteTree>(
      this, "mission_runner/run_tree",
      [this](const auto &, const auto & goal) { return accept(goal); },
      [this](const auto &) {
        wake_.notify_one();
        return rclcpp_action::CancelResponse::ACCEPT;
      },
      [this](auto goal) {
        {
          std::lock_guard lock(mutex_);
          pending_ = std::move(goal);
        }
        wake_.notify_one();
      });
  }

  ~MissionRunner() override { stop(); }

  void start() { worker_ = std::thread([this] { work(); }); }

  void request_stop()
  {
    stopping_ = true;
    wake_.notify_one();
  }

  void stop()
  {
    request_stop();
    if (worker_.joinable()) worker_.join();
  }

  bool busy() const { return busy_; }

private:
  rclcpp_action::GoalResponse accept(const ExecuteTree::Goal::ConstSharedPtr & goal)
  {
    static const std::regex tree_id("[a-z][a-z0-9_]*");
    if (stopping_ || goal->payload.empty() || !std::regex_match(goal->target_tree, tree_id) ||
        busy_.exchange(true))
    {
      return rclcpp_action::GoalResponse::REJECT;
    }
    return rclcpp_action::GoalResponse::ACCEPT_AND_EXECUTE;
  }

  void work()
  {
    BT::RosNodeParams params;
    params.nh = shared_from_this();
    params.default_port_value = "task_manager/run_task";
    params.wait_for_server_timeout = task_timeout_;
    params.server_timeout = task_timeout_;
    BT::BehaviorTreeFactory factory;
    mission_runner::register_tasks(factory, params);
    while (true)
    {
      std::unique_lock lock(mutex_);
      wake_.wait(lock, [this] { return pending_ || stopping_; });
      if (!pending_) return;
      auto goal = std::move(pending_);
      lock.unlock();
      execute(factory, goal);
    }
  }

  void execute(const BT::BehaviorTreeFactory & factory, const std::shared_ptr<TreeGoal> & goal)
  {
    auto result = std::make_shared<ExecuteTree::Result>();
    auto state = BT::NodeStatus::FAILURE;
    try
    {
      const auto & request = *goal->get_goal();
      auto tree = mission_runner::load_tree(
        factory, missions_dir_ / (request.target_tree + ".xml"), request.target_tree, request.payload);
      state = tick(tree, *goal);
      tree.haltTree();
    }
    catch (const BT::BehaviorTreeException & error)
    {
      result->return_message = error.what();
      RCLCPP_WARN(get_logger(), "%s", error.what());
    }
    result->node_status.status = static_cast<uint8_t>(state);
    busy_ = false;
    if (goal->is_canceling()) goal->canceled(result);
    else if (state == BT::NodeStatus::SUCCESS) goal->succeed(result);
    else goal->abort(result);
  }

  BT::NodeStatus tick(BT::Tree & tree, const TreeGoal & goal)
  {
    auto next = get_clock()->now();
    while (!stopping_ && !goal.is_canceling())
    {
      const auto now = get_clock()->now();
      if (now >= next || now + tick_period_ < next)
      {
        const auto state = tree.tickExactlyOnce();
        if (state != BT::NodeStatus::RUNNING) return state;
        next = now + tick_period_;
      }
      std::unique_lock lock(mutex_);
      wake_.wait_for(lock, 10ms);
    }
    return BT::NodeStatus::FAILURE;
  }

  std::filesystem::path missions_dir_;
  rclcpp::Duration tick_period_;
  std::chrono::milliseconds task_timeout_;
  std::atomic<bool> busy_{false};
  std::atomic<bool> stopping_{false};
  std::mutex mutex_;
  std::condition_variable wake_;
  std::shared_ptr<TreeGoal> pending_;
  std::thread worker_;
  rclcpp_action::Server<ExecuteTree>::SharedPtr server_;
};
}  // namespace

int main(int argc, char ** argv)
{
  rclcpp::init(argc, argv, rclcpp::InitOptions(), rclcpp::SignalHandlerOptions::None);
  std::signal(SIGINT, on_signal);
  std::signal(SIGTERM, on_signal);
  auto node = std::make_shared<MissionRunner>();
  rclcpp::executors::SingleThreadedExecutor executor;
  executor.add_node(node);
  node->start();
  while (!stop_signal && rclcpp::ok()) executor.spin_once(50ms);
  node->request_stop();
  while (node->busy() && rclcpp::ok()) executor.spin_once(50ms);
  node->stop();
  rclcpp::shutdown();
  return 0;
}
