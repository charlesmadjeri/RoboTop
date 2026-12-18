import pytest
from brain_fixtures import URDF_PATH
from so101_brain.arm_kinematics import ArmKinematics
from so101_brain.brain_node import BrainNode
from test_brain_node import build_fake_node, vector_msg


@pytest.fixture(scope="module")
def kinematics():
    return ArmKinematics(URDF_PATH)


@pytest.fixture
def node(kinematics):
    return build_fake_node(kinematics, with_homing=True)


def test_move_tcp_turns_only_the_wrist_roll_after_the_ik(node, kinematics):
    assert BrainNode.move_tcp(node, [0.25, 0.1, 0.05], 0.6) is True
    assert node._interpolator.target[4] == 0.6


def test_a_move_with_a_wrist_roll_points_the_gripper_down_and_one_without_does_not_care(node, kinematics):
    BrainNode.move_tcp(node, [0.25, 0.1, 0.05], 0.0)
    assert kinematics.tilt(node._interpolator.target) < 0.1
    assert BrainNode.move_tcp(node, list(kinematics.position([0.3, -0.6, 0.4, 0.2, 0.0]))) is True


def test_move_tcp_takes_over_from_a_teleop_hold(node, kinematics):
    BrainNode._cb_instruction_vector(node, vector_msg(x=1.0))
    pos = kinematics.position([0.3, -0.6, 0.4, 0.2, 0.0])
    BrainNode.move_tcp(node, list(pos))
    BrainNode._cb_instruction_vector(node, vector_msg())
    assert kinematics.position(node._interpolator.target) == pytest.approx(pos, abs=1e-3)


def test_the_arm_arrived_needs_the_command_and_the_measure_at_the_target(node, kinematics):
    pos = kinematics.position([0.3, -0.6, 0.4, 0.2, 0.0])
    BrainNode.move_tcp(node, list(pos))
    assert BrainNode.arm_arrived(node) is False
    node._interpolator.commanded = list(node._interpolator.target)
    assert BrainNode.arm_arrived(node) is False
    node._current_q = list(node._interpolator.target)
    assert BrainNode.arm_arrived(node) is True
