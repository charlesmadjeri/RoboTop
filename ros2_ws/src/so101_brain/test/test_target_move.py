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


def test_a_target_that_needs_a_tilted_gripper_is_refused_with_its_angle(kinematics):
    with pytest.raises(TargetRefused, match="tilted gripper"):
        solve_target(kinematics, [0.3, 0.0, 0.25], REACHABLE_Q, 0.05, upright=True)


def test_a_pick_target_is_reached_with_the_gripper_pointing_down(kinematics):
    q = solve_target(kinematics, [0.25, 0.1, 0.02], REACHABLE_Q, 0.01, upright=True)
    assert kinematics.tilt(q) < 0.1


def test_the_cube_ends_between_the_pads_not_at_the_fixed_jaw(kinematics):
    from so101_brain.target_move import PAD_OFFSET_M, jaw_direction
    target = [0.22, 0.05, 0.03]
    q = solve_target(kinematics, target, REACHABLE_Q, 0.01, True, 0.4)
    tcp = kinematics.position(q)
    middle = tcp[:2] + PAD_OFFSET_M * jaw_direction(kinematics, q)
    assert middle == pytest.approx(target[:2], abs=0.005)
    assert q[WRIST_ROLL_INDEX] == pytest.approx(0.4, abs=0.01)


def test_a_move_without_a_wrist_roll_is_not_shifted(kinematics):
    target = list(kinematics.position(REACHABLE_Q))
    q = solve_target(kinematics, target, REACHABLE_Q, 0.01)
    assert kinematics.error(q, target) < 0.01
