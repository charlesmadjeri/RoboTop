import rclpy
from interactive_markers import InteractiveMarkerServer
from rclpy.node import Node
from std_srvs.srv import Trigger
from visualization_msgs.msg import InteractiveMarkerFeedback

from so101_brain.button_markers import BUTTONS, button_marker


class ButtonPanel:
    def __init__(self, clients):
        self._clients = clients

    def on_feedback(self, feedback):
        if feedback.event_type != InteractiveMarkerFeedback.BUTTON_CLICK:
            return
        client = self._clients.get(feedback.marker_name)
        if client is not None:
            client.call_async(Trigger.Request())


def main(args=None):
    rclpy.init(args=args)
    node = Node("rviz_buttons")
    clients = {button.name: node.create_client(Trigger, button.service) for button in BUTTONS}
    panel = ButtonPanel(clients)
    server = InteractiveMarkerServer(node, "rviz_buttons")
    for button in BUTTONS:
        server.insert(button_marker(button), feedback_callback=panel.on_feedback)
    server.applyChanges()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    server.shutdown()
    node.destroy_node()
    rclpy.try_shutdown()
