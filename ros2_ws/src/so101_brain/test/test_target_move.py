import pytest
from brain_fixtures import REACHABLE_Q, URDF_PATH
from so101_brain.arm_kinematics import ArmKinematics
from so101_brain.joint_interpolator import JointInterpolator
from so101_brain.target_move import WRIST_ROLL_INDEX, TargetRefused, solve_target, with_wrist_roll


@pytest.fixture(scope="module")
def kinematics():
    return ArmKinematics(URDF_PATH)


def test_a_reachable_target_gives_joints_that_reach_it(kinematics):
    target = list(kinematics.position(REACHABLE_Q))
    q = solve_target(kinematics, target, REACHABLE_Q, 0.01)
    assert kinematics.error(q, target) < 0.01


def test_an_unreachable_target_is_refused_with_its_error(kinematics):
    with pytest.raises(TargetRefused, match="unreachable"):
        solve_target(kinematics, [5.0, 0.0, 0.0], REACHABLE_Q, 0.01)


def test_the_wrist_roll_is_set_after_the_ik_and_the_other_joints_stay(kinematics):
    turned = with_wrist_roll(REACHABLE_Q, 0.7)
    assert turned[WRIST_ROLL_INDEX] == 0.7
    assert turned[:WRIST_ROLL_INDEX] == REACHABLE_Q[:WRIST_ROLL_INDEX]
    assert REACHABLE_Q[WRIST_ROLL_INDEX] != 0.7


def test_the_wrist_roll_bounds_come_from_the_urdf(kinematics):
    low, high = kinematics.joint_bounds(WRIST_ROLL_INDEX)
    assert low < 0.0 < high


def test_the_interpolator_is_at_target_only_once_the_command_caught_up():
    interpolator = JointInterpolator(2, max_step=0.1)
    interpolator.start([0.0, 0.0])
    assert interpolator.at_target()
    interpolator.target = [0.25, 0.0]
    assert not interpolator.at_target()
    for _ in range(3):
        interpolator.step()
    assert interpolator.at_target()
