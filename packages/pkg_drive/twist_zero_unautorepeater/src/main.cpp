#include <chrono>

#include "rclcpp/rclcpp.hpp"
#include "geometry_msgs/msg/twist.hpp"

using namespace std::chrono_literals;

/* This node subscribes to a Twist (cmd_vel) message,
 * applies a PT1 regulator to it,
 * and publishes the result */

class TwistZeroUnautorepeater : public rclcpp::Node {
public:
    TwistZeroUnautorepeater() : Node("twist_zero_unautorepeater") {

        // allow overriding QoS settings
        this->sub_options_.qos_overriding_options = rclcpp::QosOverridingOptions::with_default_policies();
        this->pub_options_.qos_overriding_options = rclcpp::QosOverridingOptions::with_default_policies();
        auto qos = rclcpp::QoS(10);
        qos.best_effort();
        subscription_ = this->create_subscription<geometry_msgs::msg::Twist>(
            "twist_zero_unautorepeater/in", qos, std::bind(&TwistZeroUnautorepeater::topic_callback, this, std::placeholders::_1), this->sub_options_);
        publisher_ = this->create_publisher<geometry_msgs::msg::Twist>("twist_zero_unautorepeater/out", qos, this->pub_options_);

        RCLCPP_INFO(this->get_logger(), "twist unautorepeater online!");
    }

private:
    bool is_twist_zeroed(const geometry_msgs::msg::Twist &msg) {
        return !(msg.linear.x || msg.linear.y || msg.linear.z || msg.angular.x || msg.angular.y || msg.angular.z);
    }


    void topic_callback(const geometry_msgs::msg::Twist &msg) {
        if (is_twist_zeroed(last_value) && is_twist_zeroed(msg))
            return;

        this->publisher_->publish(msg);

        this->last_value = msg;
    }

    rclcpp::SubscriptionOptions sub_options_;
    rclcpp::PublisherOptions pub_options_;
    rclcpp::Subscription<geometry_msgs::msg::Twist>::SharedPtr subscription_;
    rclcpp::Publisher<geometry_msgs::msg::Twist>::SharedPtr publisher_;

    geometry_msgs::msg::Twist last_value;
};


int main(int argc, char *argv[]) {
    rclcpp::init(argc, argv);
    rclcpp::spin(std::make_shared<TwistZeroUnautorepeater>());
    rclcpp::shutdown();
    return 0;
}
