#include "so101_rviz_panel/control_panel.hpp"

#include <pluginlib/class_list_macros.hpp>
#include <rviz_common/display_context.hpp>

#include <QMetaObject>
#include <QPushButton>
#include <QVBoxLayout>

namespace so101_rviz_panel
{

ControlPanel::ControlPanel(QWidget * parent)
: rviz_common::Panel(parent), status_(new QLabel("Ready")), cube_label_(new QLabel("Cube: not seen")),
  box_label_(new QLabel("Drop box: not seen"))
{
  auto * layout = new QVBoxLayout(this);
  auto * reset = new QPushButton("Reset");
  auto * pick = new QPushButton("Pick and place");
  layout->addWidget(reset);
  layout->addWidget(pick);
  layout->addWidget(status_);
  layout->addWidget(cube_label_);
  layout->addWidget(box_label_);
  layout->addStretch();
  connect(reset, &QPushButton::clicked, this, [this]() {call(reset_client_, "Reset");});
  connect(pick, &QPushButton::clicked, this, [this]() {call(pick_client_, "Pick and place");});
}

void ControlPanel::onInitialize()
{
  auto node = getDisplayContext()->getRosNodeAbstraction().lock()->get_raw_node();
  reset_client_ = node->create_client<std_srvs::srv::Trigger>("/reset_scene");
  pick_client_ = node->create_client<std_srvs::srv::Trigger>("/start_pick");
  cube_sub_ = node->create_subscription<geometry_msgs::msg::PoseStamped>(
    "/object_position", 1, [this](geometry_msgs::msg::PoseStamped::ConstSharedPtr msg) {
      show(cube_label_, "Cube", *msg);
    });
  box_sub_ = node->create_subscription<geometry_msgs::msg::PoseStamped>(
    "/drop_box_position", 1, [this](geometry_msgs::msg::PoseStamped::ConstSharedPtr msg) {
      show(box_label_, "Drop box", *msg);
    });
}

void ControlPanel::call(const Client & client, const std::string & action)
{
  if (!client || !client->service_is_ready()) {
    status_->setText(QString::fromStdString(action + ": service not available"));
    return;
  }
  client->async_send_request(std::make_shared<std_srvs::srv::Trigger::Request>());
  status_->setText(QString::fromStdString(action + ": sent"));
}

void ControlPanel::show(
  QLabel * label, const std::string & name, const geometry_msgs::msg::PoseStamped & pose)
{
  const auto & p = pose.pose.position;
  const QString text = QString("%1: x %2  y %3  z %4 m")
    .arg(QString::fromStdString(name))
    .arg(p.x, 0, 'f', 3)
    .arg(p.y, 0, 'f', 3)
    .arg(p.z, 0, 'f', 3);
  QMetaObject::invokeMethod(label, "setText", Qt::QueuedConnection, Q_ARG(QString, text));
}

}  // namespace so101_rviz_panel

PLUGINLIB_EXPORT_CLASS(so101_rviz_panel::ControlPanel, rviz_common::Panel)
