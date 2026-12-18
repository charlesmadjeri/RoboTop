#!/usr/bin/env python3
from pathlib import Path
import rclpy
import rclpy.node
from ament_index_python.packages import get_package_share_directory
from geometry_msgs.msg import PoseStamped, Vector3Stamped
from rclpy.executors import ExternalShutdownException
from sensor_msgs.msg import JointState
from so101_brain.arm_kinematics import ArmKinematics
from so101_brain.gripper_controller import GRIPPER_CLOSED_PCT, GRIPPER_OPEN_PCT, GripperController, gripper_rad_to_pct
from so101_brain.joint_interpolator import JointInterpolator
from so101_brain.pick_coordinator import PickCoordinator
from so101_brain.target_move import WRIST_ROLL_INDEX, TargetRefused, solve_target, with_wrist_roll

ARM_JOINT_NAMES = ["shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll"]
JOINT_NAMES = ARM_JOINT_NAMES + ["gripper"]
BASE_FRAME = "base_link"
REACH_TOLERANCE_M = 0.01
CONTROL_PERIOD_S = 0.02
ARRIVAL_TOLERANCE_RAD = 0.02


def default_urdf_path() -> str:
    return str(Path(get_package_share_directory("so101_description")) / "urdf" / "so101.urdf")


class BrainNode(rclpy.node.Node):

    def __init__(self):
        super().__init__("so101_brain")
        urdf_path = self.declare_parameter("urdf_path", "").value or default_urdf_path()
        self._step_size_m = self.declare_parameter("step_size_m", 0.01).value
        self._max_vector = self.declare_parameter("max_vector_component", 3.0).value
        max_joint_step = self.declare_parameter("max_joint_step_rad", 0.015).value
        self._gripper = GripperController(
            open_pct=self.declare_parameter("gripper_open_pct", GRIPPER_OPEN_PCT).value,
            closed_pct=self.declare_parameter("gripper_closed_pct", GRIPPER_CLOSED_PCT).value,
            grasp_min_rad=self.declare_parameter("grasp_min_rad", -0.2).value,
            grasp_max_rad=self.declare_parameter("grasp_max_rad", 0.85).value,
            settle_tol_rad=self.declare_parameter("gripper_settle_tolerance_rad", 0.005).value,
            settle_ticks=self.declare_parameter("gripper_settle_ticks", 5).value,
            timeout_ticks=self.declare_parameter("gripper_timeout_ticks", 100).value,
        )
        self._kinematics = ArmKinematics(urdf_path)
        self._interpolator = JointInterpolator(len(ARM_JOINT_NAMES), max_joint_step)
        self._current_q = [0.0] * len(ARM_JOINT_NAMES)
        self._teleop_active = False
        self._homing_q: list[float] | None = None
        self._homing_gripper_pct: float | None = None
        self._pose_pub = self.create_publisher(PoseStamped, "/end_effector_pose", 10)
        self._command_pub = self.create_publisher(JointState, "/joint_command", 10)
        self.create_subscription(JointState, "/joint_states", self._cb_joint_states, 10)
        self.create_subscription(Vector3Stamped, "/instruction_vector", self._cb_instruction_vector, 1)
        self.create_subscription(PoseStamped, "/go_to_target", self._cb_go_to_target, 1)
        self.create_timer(CONTROL_PERIOD_S, self._control_loop)
        self._pick = PickCoordinator(self, self._kinematics.joint_bounds(WRIST_ROLL_INDEX))
        self.get_logger().info("Brain node ready.")

    @property
    def has_homing_pose(self) -> bool:
        return self._homing_q is not None and self._homing_gripper_pct is not None

    @property
    def gripper_settled(self) -> bool:
        return self._gripper.settled

    def _cb_joint_states(self, msg: JointState):
        positions = dict(zip(msg.name, msg.position))
        if not all(name in positions for name in JOINT_NAMES):
            return
        self._current_q = [float(positions[name]) for name in ARM_JOINT_NAMES]
        self._gripper.current_rad = float(positions["gripper"])
        if not self.has_homing_pose:
            self._homing_q = list(self._current_q)
            self._homing_gripper_pct = gripper_rad_to_pct(self._gripper.current_rad)
            self.get_logger().info(f"Homing pose captured: arm={self._homing_q}, gripper={self._homing_gripper_pct:.1f}%")
        if not self._interpolator.ready:
            self._interpolator.start(self._current_q)
        self._publish_end_effector_pose()

    def _publish_end_effector_pose(self):
        position, quat = self._kinematics.pose(self._current_q)
        msg = PoseStamped()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = BASE_FRAME
        msg.pose.position.x, msg.pose.position.y, msg.pose.position.z = (float(v) for v in position)
        msg.pose.orientation.x, msg.pose.orientation.y, msg.pose.orientation.z, msg.pose.orientation.w = (float(v) for v in quat)
        self._pose_pub.publish(msg)

    def _publish_joint_command(self, names: list[str], positions: list[float]):
        msg = JointState()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.name = list(names)
        msg.position = [float(v) for v in positions]
        self._command_pub.publish(msg)

    def command_gripper(self, pct: float) -> bool:
        if not self.has_homing_pose:
            self.get_logger().warn("Gripper command refused: homing pose not captured yet")
            return False
        self._publish_joint_command(["gripper"], [self._gripper.start_command(pct)])
        return True

    def open_gripper(self) -> bool:
        return self.command_gripper(self._gripper.open_pct)

    def close_gripper(self) -> bool:
        return self.command_gripper(self._gripper.closed_pct)

    def is_object_held(self) -> bool:
        return self._gripper.is_object_held()

    def go_to_homing(self) -> bool:
        if not self.has_homing_pose or not self._interpolator.ready:
            self.get_logger().warn("go_to_homing refused: homing pose not captured yet")
            return False
        self._teleop_active = False
        self._interpolator.start(self._current_q)
        self._interpolator.target = list(self._homing_q)
        self.command_gripper(self._homing_gripper_pct)
        self.get_logger().info("Returning to homing pose via interpolated trajectory.")
        return True

    def is_at_homing(self, tolerance_rad: float = 0.02) -> bool:
        if not self.has_homing_pose:
            return False
        return all(abs(c - h) <= tolerance_rad for c, h in zip(self._current_q, self._homing_q)) and self._gripper.settled

    def _clamp(self, value: float) -> float:
        return max(-self._max_vector, min(self._max_vector, float(value)))

    def _cb_instruction_vector(self, msg: Vector3Stamped):
        if not self.has_homing_pose or not self._interpolator.ready:
            return
        vector = [self._clamp(msg.vector.x), self._clamp(msg.vector.y), self._clamp(msg.vector.z)]
        if not any(vector):
            if self._teleop_active:
                self._teleop_active = False
                self._interpolator.hold()
            return
        self._teleop_active = True
        commanded = self._interpolator.commanded
        origin = self._kinematics.position(commanded)
        target = [float(origin[i] + vector[i] * self._step_size_m) for i in range(3)]
        try:
            q_sol = self._kinematics.solve(target, commanded)
        except ValueError as error:
            self.get_logger().warn(f"IK skipped: {error}")
            return
        if self._kinematics.error(q_sol, target) < REACH_TOLERANCE_M:
            self._interpolator.target = q_sol

    def _cb_go_to_target(self, msg: PoseStamped) -> bool:
        frame = msg.header.frame_id
        if frame not in ("", BASE_FRAME):
            self.get_logger().warn(f"go_to_target refused: header.frame_id must be {BASE_FRAME}, got {frame}")
            return False
        return self.move_tcp([msg.pose.position.x, msg.pose.position.y, msg.pose.position.z])

    def move_tcp(self, target: list[float], wrist_roll: float | None = None) -> bool:
        if not self.has_homing_pose or not self._interpolator.ready:
            self.get_logger().warn("move refused: homing pose not captured yet")
            return False
        try:
            q = solve_target(self._kinematics, target, self._current_q, REACH_TOLERANCE_M, wrist_roll is not None, wrist_roll)
        except TargetRefused as error:
            self.get_logger().warn(f"move refused: {error}")
            return False
        self._teleop_active = False
        self._interpolator.target = q if wrist_roll is None else with_wrist_roll(q, wrist_roll)
        return True

    def arm_arrived(self, tolerance_rad: float = ARRIVAL_TOLERANCE_RAD) -> bool:
        reached = all(abs(c - t) <= tolerance_rad for c, t in zip(self._current_q, self._interpolator.target))
        return self._interpolator.at_target() and reached

    def _control_loop(self):
        if not self.has_homing_pose or not self._interpolator.ready:
            return
        self._gripper.update_settle()
        q = self._interpolator.step()
        if q is not None:
            self._publish_joint_command(ARM_JOINT_NAMES, q)


def main(args=None):
    rclpy.init(args=args)
    node = BrainNode()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
