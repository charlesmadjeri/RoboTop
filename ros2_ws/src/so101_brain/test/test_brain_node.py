import logging
from types import SimpleNamespace

import pytest
from geometry_msgs.msg import PoseStamped, Vector3Stamped
from sensor_msgs.msg import JointState

from so101_brain.arm_kinematics import ArmKinematics
from so101_brain.brain_node import ARM_JOINT_NAMES, BASE_FRAME, BrainNode, JOINT_NAMES, default_urdf_path
from so101_brain.gripper_controller import GripperController
from so101_brain.joint_interpolator import JointInterpolator

REACHABLE_Q = [0.0, -0.5, 0.5, 0.0, 0.0]


class _FakeNode(SimpleNamespace):
    has_homing_pose = BrainNode.has_homing_pose
    gripper_settled = BrainNode.gripper_settled


def build_fake_node(kinematics, with_homing: bool = True):
    interpolator = JointInterpolator(5, max_step=0.015)
    if with_homing:
        interpolator.start(REACHABLE_Q)
    published_commands, published_poses = [], []
    gripper = GripperController(settle_ticks=3, timeout_ticks=50)
    if with_homing:
        gripper.current_rad = 1.0
    fake = _FakeNode(
        _kinematics=kinematics,
        _interpolator=interpolator,
        _gripper=gripper,
        _current_q=list(REACHABLE_Q) if with_homing else [0.0] * 5,
        _teleop_active=False,
        _step_size_m=0.01,
        _max_vector=3.0,
        _homing_q=list(REACHABLE_Q) if with_homing else None,
        _homing_gripper_pct=61.0 if with_homing else None,
        _pose_pub=SimpleNamespace(publish=published_poses.append),
        _command_pub=SimpleNamespace(publish=published_commands.append),
        published_commands=published_commands,
        published_poses=published_poses,
        get_clock=lambda: SimpleNamespace(now=lambda: SimpleNamespace(to_msg=lambda: None)),
        get_logger=lambda: logging.getLogger("brain"),
    )
    for name in (
        "_clamp", "_publish_end_effector_pose", "_publish_joint_command", "command_gripper", "open_gripper",
        "close_gripper", "is_object_held", "go_to_homing", "is_at_homing", "move_tcp", "arm_arrived",
    ):
        setattr(fake, name, getattr(BrainNode, name).__get__(fake, _FakeNode))
    return fake


@pytest.fixture(scope="module")
def kinematics():
    return ArmKinematics(default_urdf_path())


@pytest.fixture
def node(kinematics):
    return build_fake_node(kinematics, with_homing=True)


@pytest.fixture
def uninitialized_node(kinematics):
    return build_fake_node(kinematics, with_homing=False)


def vector_msg(x=0.0, y=0.0, z=0.0) -> Vector3Stamped:
    msg = Vector3Stamped()
    msg.vector.x, msg.vector.y, msg.vector.z = float(x), float(y), float(z)
    return msg


def pose_msg(x: float, y: float, z: float, frame_id: str = BASE_FRAME) -> PoseStamped:
    msg = PoseStamped()
    msg.header.frame_id = frame_id
    msg.pose.position.x, msg.pose.position.y, msg.pose.position.z = float(x), float(y), float(z)
    return msg


def joint_state_msg(q: list[float], gripper_rad: float = 1.0) -> JointState:
    msg = JointState()
    msg.name = list(JOINT_NAMES)
    msg.position = list(q) + [float(gripper_rad)]
    return msg


def test_a_key_press_moves_the_target_one_step_along_the_axis(node, kinematics):
    start_pos = kinematics.position(REACHABLE_Q)
    BrainNode._cb_instruction_vector(node, vector_msg(x=1.0))
    target_pos = kinematics.position(node._interpolator.target)
    assert target_pos[0] == pytest.approx(start_pos[0] + 0.01, abs=1e-3)
    BrainNode._control_loop(node)
    assert len(node.published_commands) == 1


def test_idle_zero_vectors_do_not_cancel_a_go_to_target_move(node, kinematics):
    pos = kinematics.position([0.2, -0.4, 0.3, 0.1, 0.0])
    assert BrainNode._cb_go_to_target(node, pose_msg(*pos)) is True
    target_before = list(node._interpolator.target)
    BrainNode._cb_instruction_vector(node, vector_msg())
    assert node._interpolator.target == target_before


def test_releasing_the_keys_stops_the_motion_where_it_is(node):
    BrainNode._cb_instruction_vector(node, vector_msg(y=1.0))
    BrainNode._control_loop(node)
    BrainNode._cb_instruction_vector(node, vector_msg())
    assert node._interpolator.target == node._interpolator.commanded


def test_oversized_vector_components_are_clamped(node, kinematics):
    start_pos = kinematics.position(REACHABLE_Q)
    BrainNode._cb_instruction_vector(node, vector_msg(x=50.0))
    target_pos = kinematics.position(node._interpolator.target)
    assert target_pos[0] == pytest.approx(start_pos[0] + 0.03, abs=1e-3)


def test_go_to_target_accepts_a_reachable_pose(node, kinematics):
    pos = kinematics.position([0.3, -0.6, 0.4, 0.2, 0.0])
    assert BrainNode._cb_go_to_target(node, pose_msg(*pos)) is True
    assert kinematics.position(node._interpolator.target) == pytest.approx(pos, abs=1e-3)


def test_go_to_target_refuses_an_unreachable_pose_and_keeps_the_target(node):
    before = list(node._interpolator.target)
    assert BrainNode._cb_go_to_target(node, pose_msg(5.0, 0.0, 0.0)) is False
    assert node._interpolator.target == before


def test_go_to_target_names_the_frame_it_refuses(node, caplog):
    with caplog.at_level(logging.WARNING):
        assert BrainNode._cb_go_to_target(node, pose_msg(0.2, 0.0, 0.2, frame_id="world")) is False
    assert "world" in caplog.text and BASE_FRAME in caplog.text


def test_refuses_commands_until_homing_pose_is_captured(uninitialized_node, kinematics):
    pos = kinematics.position(REACHABLE_Q)
    assert BrainNode._cb_go_to_target(uninitialized_node, pose_msg(*pos)) is False
    assert uninitialized_node.open_gripper() is False
    assert uninitialized_node.go_to_homing() is False
    assert uninitialized_node.published_commands == []


def test_captures_homing_pose_once_from_first_joint_states(uninitialized_node):
    first_q, second_q = [0.1, -0.4, 0.3, 0.0, 0.0], [0.5, -0.2, 0.1, 0.2, 0.1]
    BrainNode._cb_joint_states(uninitialized_node, joint_state_msg(first_q, 1.2))
    BrainNode._cb_joint_states(uninitialized_node, joint_state_msg(second_q, 0.2))
    assert uninitialized_node._homing_q == first_q
    assert uninitialized_node._current_q == second_q


def test_go_to_homing_uses_interpolated_move_never_a_jump(uninitialized_node):
    homing_q, moved_q = [0.0, -0.5, 0.5, 0.0, 0.0], [0.4, -0.2, 0.2, 0.1, 0.0]
    BrainNode._cb_joint_states(uninitialized_node, joint_state_msg(homing_q, 1.0))
    BrainNode._cb_joint_states(uninitialized_node, joint_state_msg(moved_q, 0.5))
    assert uninitialized_node.go_to_homing() is True
    BrainNode._control_loop(uninitialized_node)
    arm_cmd = next(cmd for cmd in uninitialized_node.published_commands if list(cmd.name) == ARM_JOINT_NAMES)
    assert max(abs(a - b) for a, b in zip(arm_cmd.position, moved_q)) <= 0.015 + 1e-6


def test_gripper_open_and_close_wait_for_settled_position(node):
    assert node.close_gripper() is True and node.gripper_settled is False
    assert list(node.published_commands[-1].name) == ["gripper"]
    for rad in (0.7, 0.4, 0.25):
        BrainNode._cb_joint_states(node, joint_state_msg(REACHABLE_Q, rad))
        BrainNode._control_loop(node)
    assert node.gripper_settled is False
    for _ in range(3):
        BrainNode._cb_joint_states(node, joint_state_msg(REACHABLE_Q, 0.25))
        BrainNode._control_loop(node)
    assert node.gripper_settled is True


def test_grasp_check_succeeds_only_within_calibrated_held_range(node):
    for rad, expected in ((0.25, True), (-0.17, True), (-0.25, False), (1.30, False)):
        node.close_gripper()
        for _ in range(4):
            BrainNode._cb_joint_states(node, joint_state_msg(REACHABLE_Q, rad))
            BrainNode._control_loop(node)
        assert node.is_object_held() is expected
    node.open_gripper()
    for _ in range(4):
        BrainNode._cb_joint_states(node, joint_state_msg(REACHABLE_Q, 1.74))
        BrainNode._control_loop(node)
    assert node.is_object_held() is False
