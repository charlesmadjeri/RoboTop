from __future__ import annotations

from geometry_msgs.msg import PoseStamped
from rclpy.qos import DurabilityPolicy, QoSProfile
from std_msgs.msg import String
from std_srvs.srv import Trigger

from so101_brain.object_tracker import ObjectTracker
from so101_brain.pick_machine import GoHome, Gripper, Move, Observation, PickConfig, PickMachine, State
from so101_brain.place_machine import LEFT_BEHIND, PlaceConfig, PlaceMachine, PlaceState
from so101_brain.recovery import Recovery
from so101_brain.safety_monitor import SafetyMonitor
from so101_brain.yaw_schedule import wrist_roll_for_attempt

CONTROL_PERIOD_S = 0.02
OBJECT_FRAMES = ("", "world", "base_link")


def seconds(stamp) -> float:
    return stamp.sec + stamp.nanosec * 1e-9


class PickCoordinator:
    def __init__(self, node, roll_bounds: tuple[float, float]):
        self._node = node
        self._tracker = ObjectTracker()
        self._box_tracker = ObjectTracker()
        self._max_age_s = node.declare_parameter("max_object_age_s", 1.0).value
        yaw_step_deg = node.declare_parameter("yaw_step_deg", 20.0).value
        move_timeout_s = node.declare_parameter("move_timeout_s", 10.0).value
        self._machine = PickMachine(
            PickConfig(
                approach_height_m=node.declare_parameter("approach_height_m", 0.08).value,
                grasp_height_m=node.declare_parameter("grasp_height_m", 0.02).value,
                lift_height_m=node.declare_parameter("lift_height_m", 0.10).value,
                retreat_height_m=node.declare_parameter("retreat_height_m", 0.15).value,
                max_attempts=node.declare_parameter("max_attempts", 10).value,
                refresh_timeout_s=node.declare_parameter("refresh_timeout_s", 5.0).value,
                move_timeout_s=move_timeout_s,
                roll_for_attempt=lambda attempt: wrist_roll_for_attempt(attempt, yaw_step_deg, *roll_bounds),
            )
        )
        self._recovery = Recovery(move_timeout_s)
        self._recovered = False
        self._stopped = ""
        self._place = PlaceMachine(
            PlaceConfig(
                hover_height_m=node.declare_parameter("hover_height_m", 0.12).value,
                drop_descent_m=node.declare_parameter("drop_descent_m", 0.05).value,
                move_timeout_s=move_timeout_s,
            )
        )
        self._published = ""
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self._state_pub = node.create_publisher(String, "/pick_state", latched)
        node.create_subscription(PoseStamped, "/object_position", lambda msg: self._cb_position(msg, self._tracker), 1)
        node.create_subscription(PoseStamped, "/drop_box_position", lambda msg: self._cb_position(msg, self._box_tracker), 1)
        node.create_service(Trigger, "/start_pick", self._cb_start)
        node.create_timer(CONTROL_PERIOD_S, self._tick)
        self._safety = SafetyMonitor(node, self.emergency_stop)
        self._publish_state()

    def _now_s(self) -> float:
        return self._node.get_clock().now().nanoseconds * 1e-9

    def _cb_position(self, msg: PoseStamped, tracker: ObjectTracker):
        if msg.header.frame_id not in OBJECT_FRAMES:
            self._node.get_logger().warn(f"position ignored: frame {msg.header.frame_id} is not world")
            return
        position = msg.pose.position
        tracker.update((position.x, position.y, position.z), seconds(msg.header.stamp))

    def _observe(self) -> Observation:
        now_s = self._now_s()
        return Observation(
            now_s=now_s,
            cube=self._tracker.latest(now_s, self._max_age_s),
            ever_seen=self._tracker.has_sample,
            box=self._box_tracker.latest(now_s, self._max_age_s),
            box_seen=self._box_tracker.has_sample,
            at_homing=self._node.is_at_homing(),
            arrived=self._node.arm_arrived(),
            gripper_settled=self._node.gripper_settled,
            held=self._node.is_object_held(),
        )

    def emergency_stop(self, reason: str):
        self._stopped = reason
        for part in (self._machine, self._place, self._recovery):
            part.reset()
        self._publish_state()

    def _cb_start(self, request, response):
        if self._stopped or self._running or not self._node.has_homing_pose:
            response.success = False
            response.message = self._refusal()
            return response
        self._recovered = False
        self._place.reset()
        obs = self._observe()
        self._apply(self._machine.start(obs))
        self._recover_if_failed(obs)
        self._publish_state()
        response.success = self._machine.running
        response.message = self._label()
        return response

    def _refusal(self) -> str:
        if self._stopped:
            return f"emergency stop {self._stopped}, restart the node"
        return "pick already running" if self._running else "homing pose not captured yet"

    @property
    def _running(self) -> bool:
        return self._machine.running or self._place.running or self._recovery.running

    def _tick(self):
        if not self._running:
            return
        obs = self._observe()
        if self._recovery.running:
            self._recovery.step(obs.at_homing, obs.now_s)
            self._log_recovery_end()
        elif self._place.running:
            self._apply(self._place.step(obs), self._place)
            if self._place.reason == LEFT_BEHIND:
                self._place.reset()
                self._apply(self._machine.retry(obs))
        else:
            self._apply(self._machine.step(obs))
            if self._machine.state == State.LIFTED:
                self._apply(self._place.start(obs, self._machine.roll, self._machine.picked), self._place)
        self._recover_if_failed(obs)
        self._publish_state()

    def _failure(self) -> str:
        for failed in (self._place, self._machine):
            if failed.state.value == "ERROR":
                return failed.reason
        return ""

    def _recover_if_failed(self, obs: Observation):
        reason = self._failure()
        if not reason or self._recovered or reason == "homing_refused" or self._stopped:
            return
        self._recovered = True
        self._node.get_logger().warn(f"Cycle failed ({reason}): opening the gripper and going back to homing")
        self._apply(self._recovery.begin(reason, obs.now_s), self._recovery)

    def _log_recovery_end(self):
        if not self._recovery.running:
            outcome = "timed out before reaching homing" if self._recovery.timed_out else "at homing"
            self._node.get_logger().info(f"Recovery after {self._recovery.reason}: {outcome}")

    def _apply(self, actions, machine=None):
        machine = machine or self._machine
        for action in actions:
            if isinstance(action, Move):
                if not self._node.move_tcp(list(action.xyz), action.roll):
                    machine.move_refused()
                    return
            elif isinstance(action, GoHome):
                if not self._node.go_to_homing():
                    machine.home_refused()
                    return
            elif isinstance(action, Gripper):
                self._node.open_gripper() if action.open else self._node.close_gripper()

    def _label(self) -> str:
        if self._stopped:
            return f"EMERGENCY_STOP:{self._stopped}"
        if self._place.state == PlaceState.DONE:
            return State.IDLE.value
        active = self._place if self._place.state != PlaceState.IDLE else self._machine
        reason = f":{active.reason}" if active.reason else ""
        return f"{active.state.value}{reason}"

    def _publish_state(self):
        label = self._label()
        if label == self._published:
            return
        self._published = label
        self._state_pub.publish(String(data=label))
        self._node.get_logger().info(f"pick state {label} (attempt {self._machine.attempt + 1})")
