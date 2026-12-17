from __future__ import annotations

from geometry_msgs.msg import PoseStamped
from rclpy.qos import DurabilityPolicy, QoSProfile
from std_msgs.msg import String
from std_srvs.srv import Trigger

from so101_brain.object_tracker import ObjectTracker
from so101_brain.pick_machine import Gripper, Move, Observation, PickConfig, PickMachine
from so101_brain.yaw_schedule import wrist_roll_for_attempt

CONTROL_PERIOD_S = 0.02
OBJECT_FRAMES = ("", "world", "base_link")


def seconds(stamp) -> float:
    return stamp.sec + stamp.nanosec * 1e-9


class PickCoordinator:
    def __init__(self, node, roll_bounds: tuple[float, float]):
        self._node = node
        self._tracker = ObjectTracker()
        self._max_age_s = node.declare_parameter("max_object_age_s", 1.0).value
        yaw_step_deg = node.declare_parameter("yaw_step_deg", 20.0).value
        self._machine = PickMachine(
            PickConfig(
                approach_height_m=node.declare_parameter("approach_height_m", 0.10).value,
                grasp_height_m=node.declare_parameter("grasp_height_m", 0.02).value,
                lift_height_m=node.declare_parameter("lift_height_m", 0.10).value,
                retreat_height_m=node.declare_parameter("retreat_height_m", 0.15).value,
                max_attempts=node.declare_parameter("max_attempts", 10).value,
                refresh_timeout_s=node.declare_parameter("refresh_timeout_s", 5.0).value,
                move_timeout_s=node.declare_parameter("move_timeout_s", 10.0).value,
                roll_for_attempt=lambda attempt: wrist_roll_for_attempt(attempt, yaw_step_deg, *roll_bounds),
            )
        )
        self._published = ""
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self._state_pub = node.create_publisher(String, "/pick_state", latched)
        node.create_subscription(PoseStamped, "/object_position", self._cb_object, 1)
        node.create_service(Trigger, "/start_pick", self._cb_start)
        node.create_timer(CONTROL_PERIOD_S, self._tick)
        self._publish_state()

    def _now_s(self) -> float:
        return self._node.get_clock().now().nanoseconds * 1e-9

    def _cb_object(self, msg: PoseStamped):
        if msg.header.frame_id not in OBJECT_FRAMES:
            self._node.get_logger().warn(f"/object_position ignored: frame {msg.header.frame_id} is not world")
            return
        position = msg.pose.position
        self._tracker.update((position.x, position.y, position.z), seconds(msg.header.stamp))

    def _observe(self) -> Observation:
        now_s = self._now_s()
        return Observation(
            now_s=now_s,
            cube=self._tracker.latest(now_s, self._max_age_s),
            ever_seen=self._tracker.has_sample,
            arrived=self._node.arm_arrived(),
            gripper_settled=self._node.gripper_settled,
            held=self._node.is_object_held(),
        )

    def _cb_start(self, request, response):
        if self._machine.running or not self._node.has_homing_pose:
            response.success = False
            response.message = "pick already running" if self._machine.running else "homing pose not captured yet"
            return response
        self._apply(self._machine.start(self._observe()))
        self._publish_state()
        response.success = self._machine.running
        response.message = self._label()
        return response

    def _tick(self):
        if not self._machine.running:
            return
        self._apply(self._machine.step(self._observe()))
        self._publish_state()

    def _apply(self, actions):
        for action in actions:
            if isinstance(action, Move):
                if not self._node.move_tcp(list(action.xyz), action.roll):
                    self._machine.move_refused()
                    return
            elif isinstance(action, Gripper):
                self._node.open_gripper() if action.open else self._node.close_gripper()

    def _label(self) -> str:
        reason = f":{self._machine.reason}" if self._machine.reason else ""
        return f"{self._machine.state.value}{reason}"

    def _publish_state(self):
        label = self._label()
        if label == self._published:
            return
        self._published = label
        self._state_pub.publish(String(data=label))
        self._node.get_logger().info(f"pick state {label} (attempt {self._machine.attempt + 1})")
