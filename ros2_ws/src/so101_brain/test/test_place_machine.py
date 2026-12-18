import pytest
from so101_brain.object_tracker import Sample
from so101_brain.machine_types import GoHome, Gripper, Move, Observation
from so101_brain.place_machine import LEFT_BEHIND, PlaceConfig, PlaceMachine, PlaceState

BOX = Sample(xyz=(0.1, -0.2, 0.0), stamp_s=1.0)
CONFIG = PlaceConfig(hover_height_m=0.20, drop_descent_m=0.05, move_timeout_s=10.0)
ROLL = 0.3
PICKED = (0.2, 0.05)
FAR_CUBE = Sample(xyz=(0.5, 0.5, 0.025), stamp_s=100.0)


def obs(now_s=1.0, box=BOX, box_seen=True, arrived=False, settled=True, at_homing=False, cube=FAR_CUBE):
    return Observation(now_s, cube, True, arrived, settled, True, box=box, box_seen=box_seen, at_homing=at_homing)


def started():
    machine = PlaceMachine(CONFIG)
    machine.start(obs(), ROLL, PICKED)
    return machine


def test_start_goes_over_the_box_at_the_hover_height_with_the_roll_of_the_pick():
    machine = PlaceMachine(CONFIG)
    assert machine.start(obs(), ROLL, PICKED) == [Move((0.1, -0.2, 0.20), ROLL)]
    assert machine.state == PlaceState.TRANSPORT


def test_a_box_never_seen_ends_in_box_missing():
    machine = PlaceMachine(CONFIG)
    machine.start(obs(box=None, box_seen=False), ROLL, PICKED)
    assert (machine.state, machine.reason) == (PlaceState.ERROR, "box_missing")


def test_a_box_too_old_ends_in_box_stale():
    machine = PlaceMachine(CONFIG)
    machine.start(obs(box=None), ROLL, PICKED)
    assert (machine.state, machine.reason) == (PlaceState.ERROR, "box_stale")


def test_the_gripper_never_opens_while_the_arm_is_still_transporting():
    machine = started()
    assert machine.step(obs(arrived=False)) == []
    assert machine.state == PlaceState.TRANSPORT


def test_the_descent_is_exactly_the_drop_distance_below_the_hover():
    machine = started()
    machine.step(obs(arrived=True))
    [descent] = machine.step(obs(arrived=True))
    assert descent.xyz == pytest.approx((0.1, -0.2, 0.15))
    assert descent.roll == ROLL
    assert machine.state == PlaceState.DESCEND_BOX


def test_arriving_over_the_box_only_starts_the_descent_and_never_releases():
    machine = started()
    machine.step(obs(arrived=True))
    actions = machine.step(obs(arrived=True))
    assert [type(action) for action in actions] == [Move]


def test_the_cube_is_released_only_at_the_bottom_of_the_descent():
    machine = started()
    machine.step(obs(arrived=True))
    machine.step(obs(arrived=True))
    assert machine.step(obs(arrived=False)) == []
    assert machine.step(obs(arrived=True)) == [Gripper(open=True)]
    assert machine.state == PlaceState.RELEASE


def test_the_arm_rises_to_the_hover_once_the_gripper_is_open():
    machine = started()
    machine.step(obs(arrived=True))
    machine.step(obs(arrived=True))
    machine.step(obs(arrived=True))
    assert machine.step(obs(settled=False)) == []
    assert machine.step(obs()) == [Move((0.1, -0.2, 0.20), ROLL)]


def test_the_return_to_homing_starts_after_the_rise_and_ends_the_cycle_at_homing():
    machine = started()
    for arrived, settled in ((True, True), (True, True), (True, True), (False, True), (True, True)):
        machine.step(obs(arrived=arrived, settled=settled))
    assert machine.state == PlaceState.HOMING
    assert machine.step(obs(at_homing=False)) == []
    assert machine.running is True
    machine.step(obs(at_homing=True))
    assert machine.state == PlaceState.DONE
    assert machine.running is False


def test_the_homing_call_is_issued_once_when_the_rise_is_over():
    machine = started()
    actions = []
    for arrived, settled in ((True, True), (True, True), (True, True), (False, True), (True, True)):
        actions += machine.step(obs(arrived=arrived, settled=settled))
    assert actions.count(GoHome()) == 1


def test_a_move_that_never_arrives_ends_in_move_timeout():
    machine = started()
    machine.step(obs(now_s=20.0))
    assert (machine.state, machine.reason) == (PlaceState.ERROR, "move_timeout")


def test_a_homing_that_never_ends_ends_in_move_timeout():
    machine = started()
    for arrived, settled in ((True, True), (True, True), (True, True), (False, True), (True, True)):
        machine.step(obs(arrived=arrived, settled=settled))
    machine.step(obs(now_s=30.0))
    assert (machine.state, machine.reason) == (PlaceState.ERROR, "move_timeout")


def test_refused_moves_and_refused_homing_name_their_reason():
    machine = started()
    machine.move_refused()
    assert machine.reason == "ik_unreachable"
    machine.reset()
    machine.start(obs(), ROLL, PICKED)
    machine.home_refused()
    assert machine.reason == "homing_refused"
    machine.reset()
    assert (machine.state, machine.reason) == (PlaceState.IDLE, "")


def test_a_cube_still_seen_where_it_was_picked_is_left_behind():
    machine = started()
    machine.step(obs(arrived=True))
    assert machine.state == PlaceState.VERIFY_CARRY
    assert machine.step(obs(2.0, cube=Sample(xyz=(0.205, 0.055, 0.025), stamp_s=1.5))) == []
    assert (machine.state, machine.reason) == (PlaceState.ERROR, LEFT_BEHIND)


def test_a_cube_that_is_not_seen_is_taken_as_carried_once_the_wait_is_over():
    machine = started()
    machine.step(obs(arrived=True))
    assert machine.step(obs(3.5, cube=None)) == []
    assert machine.state == PlaceState.VERIFY_CARRY
    assert [type(action) for action in machine.step(obs(4.5, cube=None))] == [Move]
    assert machine.state == PlaceState.DESCEND_BOX


def test_an_old_sample_of_the_cube_on_the_table_is_not_a_verdict():
    machine = started()
    machine.step(obs(arrived=True))
    machine.step(obs(1.5, cube=Sample(xyz=(0.2, 0.05, 0.025), stamp_s=0.5)))
    assert machine.state == PlaceState.VERIFY_CARRY
