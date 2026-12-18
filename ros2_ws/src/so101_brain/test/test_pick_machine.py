from so101_brain.object_tracker import Sample
from so101_brain.machine_types import Gripper, Move, Observation
from so101_brain.pick_machine import PickConfig, PickMachine, State

CUBE = Sample(xyz=(0.2, 0.05, 0.025), stamp_s=1.0)
CONFIG = PickConfig(
    approach_height_m=0.10,
    grasp_height_m=0.02,
    lift_height_m=0.10,
    retreat_height_m=0.15,
    max_attempts=3,
    refresh_timeout_s=5.0,
    move_timeout_s=10.0,
    roll_for_attempt=lambda attempt: 0.1 * attempt,
)


def obs(now_s=1.0, cube=CUBE, ever_seen=True, arrived=False, settled=True, held=False):
    return Observation(now_s, cube, ever_seen, arrived, settled, held)


def started():
    machine = PickMachine(CONFIG)
    machine.start(obs())
    return machine


def at_check(machine, now_s=2.0):
    machine.step(obs(now_s, arrived=True))
    machine.step(obs(now_s, arrived=True))
    machine.step(obs(now_s))
    return machine.step(obs(now_s))


def test_start_opens_the_gripper_and_goes_above_the_cube_with_the_neutral_roll():
    machine = PickMachine(CONFIG)
    assert machine.start(obs()) == [Gripper(open=True), Move((0.2, 0.05, 0.10), 0.0)]
    assert machine.state == State.APPROACH


def test_a_cube_never_seen_ends_in_object_missing():
    machine = PickMachine(CONFIG)
    machine.start(obs(cube=None, ever_seen=False))
    assert (machine.state, machine.reason) == (State.ERROR, "object_missing")


def test_a_cube_too_old_ends_in_object_stale():
    machine = PickMachine(CONFIG)
    machine.start(obs(cube=None))
    assert (machine.state, machine.reason) == (State.ERROR, "object_stale")


def test_the_arm_descends_only_when_it_arrived_and_the_gripper_settled():
    machine = started()
    assert machine.step(obs(arrived=True, settled=False)) == []
    assert machine.step(obs(arrived=False)) == []
    assert machine.step(obs(arrived=True)) == [Move((0.2, 0.05, 0.02), 0.0)]


def test_a_held_cube_goes_through_close_check_and_lift():
    machine = started()
    machine.step(obs(arrived=True))
    assert machine.step(obs(arrived=True)) == [Gripper(open=False)]
    machine.step(obs(settled=False))
    assert machine.state == State.CLOSE
    machine.step(obs())
    assert machine.state == State.CHECK
    assert machine.step(obs(held=True)) == [Move((0.2, 0.05, 0.10), 0.0)]
    machine.step(obs(arrived=True, held=True))
    assert machine.state == State.VERIFY
    machine.step(obs(3.0, cube=Sample(xyz=(0.3, 0.2, 0.025), stamp_s=2.5)))
    assert machine.state == State.LIFTED


def lifted_and_verifying(machine):
    machine.step(obs(arrived=True))
    machine.step(obs(arrived=True))
    machine.step(obs())
    machine.step(obs(held=True))
    machine.step(obs(arrived=True, held=True))
    assert machine.state == State.VERIFY


def test_a_cube_still_seen_where_it_was_after_the_lift_counts_as_a_miss():
    machine = started()
    lifted_and_verifying(machine)
    assert machine.step(obs(3.0, cube=Sample(xyz=(0.205, 0.055, 0.025), stamp_s=2.5))) == [Gripper(open=True)]
    assert machine.state == State.OPEN


def test_a_cube_that_is_not_seen_after_the_lift_is_taken_as_held_once_the_wait_is_over():
    machine = started()
    lifted_and_verifying(machine)
    machine.step(obs(1.5, cube=None))
    assert machine.state == State.VERIFY
    machine.step(obs(2.5, cube=None))
    assert machine.state == State.LIFTED


def test_an_old_sample_of_the_cube_on_the_table_is_not_a_verdict():
    machine = started()
    lifted_and_verifying(machine)
    machine.step(obs(1.5, cube=CUBE))
    assert machine.state == State.VERIFY


def test_a_cube_lost_during_the_lift_counts_as_a_miss():
    machine = started()
    machine.step(obs(arrived=True))
    machine.step(obs(arrived=True))
    machine.step(obs())
    machine.step(obs(held=True))
    assert machine.state == State.LIFT
    assert machine.step(obs(arrived=True, held=False)) == [Gripper(open=True)]
    assert machine.state == State.OPEN


def test_a_miss_opens_rises_and_waits_for_a_position_stamped_after_the_rise():
    machine = started()
    assert at_check(machine) == [Gripper(open=True)]
    assert machine.step(obs(3.0)) == [Move((0.2, 0.05, 0.15), 0.0)]
    machine.step(obs(4.0, arrived=True))
    assert machine.state == State.WAIT_FRESH
    assert machine.step(obs(5.0, cube=Sample((0.3, 0.0, 0.025), 3.5))) == []
    assert machine.state == State.WAIT_FRESH


def test_the_retry_approaches_the_new_position_with_the_next_roll():
    machine = started()
    at_check(machine)
    machine.step(obs(3.0))
    machine.step(obs(4.0, arrived=True))
    actions = machine.step(obs(5.0, cube=Sample((0.3, 0.1, 0.025), 4.5)))
    assert actions == [Gripper(open=True), Move((0.3, 0.1, 0.10), 0.1)]
    assert machine.attempt == 1


def test_a_position_that_never_refreshes_ends_in_error():
    machine = started()
    at_check(machine)
    machine.step(obs(3.0))
    machine.step(obs(4.0, arrived=True))
    machine.step(obs(10.0))
    assert (machine.state, machine.reason) == (State.ERROR, "object_not_refreshed")


def test_the_attempts_run_out_after_the_configured_count():
    machine = started()
    for attempt in range(2):
        at_check(machine, now_s=2.0 + 10 * attempt)
        machine.step(obs(3.0 + 10 * attempt))
        machine.step(obs(4.0 + 10 * attempt, arrived=True))
        machine.step(obs(5.0 + 10 * attempt, cube=Sample((0.2, 0.0, 0.025), 4.5 + 10 * attempt)))
    at_check(machine, now_s=22.0)
    assert (machine.state, machine.reason) == (State.ERROR, "grasp_retries_exhausted")


def test_a_move_that_never_arrives_ends_in_move_timeout():
    machine = started()
    machine.step(obs(now_s=20.0))
    assert (machine.state, machine.reason) == (State.ERROR, "move_timeout")


def test_a_refused_move_ends_in_ik_unreachable():
    machine = started()
    machine.move_refused()
    assert (machine.state, machine.reason) == (State.ERROR, "ik_unreachable")


def test_a_finished_machine_ignores_further_steps():
    machine = started()
    machine.move_refused()
    assert machine.step(obs(arrived=True)) == []
    assert machine.running is False


def test_a_retry_goes_back_above_the_cube_with_the_next_roll():
    machine = started()
    seen = Sample(xyz=(0.21, 0.06, 0.025), stamp_s=5.0)
    actions = machine.retry(obs(6.0, cube=seen))
    assert actions == [Gripper(open=True), Move((0.21, 0.06, 0.10), 0.1)]
    assert (machine.state, machine.attempt) == (State.APPROACH, 1)


def test_a_retry_without_a_cube_or_past_the_last_attempt_fails():
    machine = started()
    machine.retry(obs(cube=None))
    assert (machine.state, machine.reason) == (State.ERROR, "object_not_refreshed")
    machine = started()
    machine.attempt = 2
    machine.retry(obs())
    assert machine.reason == "grasp_retries_exhausted"
