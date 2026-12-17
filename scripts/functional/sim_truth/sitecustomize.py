import os
import sys
from pathlib import Path

if os.environ.get("SO101_SIM_TRUTH") == "1" and Path(sys.argv[0]).name == "driver":
    from geometry_msgs.msg import PoseStamped
    from so101_driver import driver_node
    from std_srvs.srv import Trigger

    TRUTH_HZ = 10.0
    _start_sim_camera = driver_node.DriverNode._start_sim_camera

    def _truth_message(node, position):
        msg = PoseStamped()
        msg.header.frame_id = "world"
        msg.header.stamp = node.get_clock().now().to_msg()
        msg.pose.position.x, msg.pose.position.y, msg.pose.position.z = (float(value) for value in position)
        return msg

    def _start_with_truth(self):
        _start_sim_camera(self)
        sources = {
            "/sim_truth/object_position": self._robot.get_object_position,
            "/sim_truth/drop_box_position": self._robot.get_drop_box_position,
        }
        publishers = {topic: self.create_publisher(PoseStamped, topic, 1) for topic in sources}

        def publish_truth():
            for topic, source in sources.items():
                publishers[topic].publish(_truth_message(self, source()))

        def respawn(_request, response):
            self._robot.randomize_object()
            response.success = True
            return response

        self.create_timer(1.0 / TRUTH_HZ, publish_truth)
        self.create_service(Trigger, "/sim_truth/respawn", respawn)

    driver_node.DriverNode._start_sim_camera = _start_with_truth
