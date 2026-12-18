#pragma once

#include <rclcpp/rclcpp.hpp>
#include <geometry_msgs/msg/pose_stamped.hpp>
#include <rviz_common/panel.hpp>
#include <std_srvs/srv/trigger.hpp>

#include <QLabel>
#include <string>

namespace so101_rviz_panel
{

class ControlPanel : public rviz_common::Panel
{
  Q_OBJECT

public:
  explicit ControlPanel(QWidget * parent = nullptr);
  void onInitialize() override;

private:
  using Client = rclcpp::Client<std_srvs::srv::Trigger>::SharedPtr;

  void call(const Client & client, const std::string & action);
  void show(QLabel * label, const std::string & name, const geometry_msgs::msg::PoseStamped & pose);

  Client reset_client_;
  Client pick_client_;
  rclcpp::Subscription<geometry_msgs::msg::PoseStamped>::SharedPtr cube_sub_;
  rclcpp::Subscription<geometry_msgs::msg::PoseStamped>::SharedPtr box_sub_;
  QLabel * status_;
  QLabel * cube_label_;
  QLabel * box_label_;
};

}  // namespace so101_rviz_panel
