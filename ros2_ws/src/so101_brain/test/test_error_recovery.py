from types import SimpleNamespace

import pytest
from test_pick_coordinator import build, cube_msg
from test_place_coordinator import box_msg

PICK_REASONS = ["object_missing", "object_stale", "ik_unreachable", "move_timeout", "object_not_refreshed", "grasp_retries_exhausted"]
PLACE_REASONS = ["box_missing", "box_stale", "ik_unreachable", "move_timeout"]


def start(node):
    return node.services["/start_pick"](None, SimpleNamespace(success=None, message=""))


def labels(node):
    return [message.data for message in node.published]


def running_pick(node):
    node.subscriptions["/object_position"](cube_msg())
    start(node)
    node.homing_calls = 0
    node.gripper_calls.clear()


def fail_in_step(machine, reason):
    machine.step = lambda obs: machine._fail(reason)


@pytest.mark.parametrize("reason", PICK_REASONS)
def test_each_pick_error_goes_back_to_homing_with_the_gripper_open(reason):
    node, coordinator = build()
    running_pick(node)
    fail_in_step(coordinator._machine, reason)
    node.timers[0]()
    assert node.homing_calls == 1
    assert node.gripper_calls == ["open"]
    assert labels(node)[-1] == f"ERROR:{reason}"


@pytest.mark.parametrize("reason", PLACE_REASONS)
def test_each_place_error_goes_back_to_homing_with_the_gripper_open(reason):
    node, coordinator = build()
    node.is_object_held = lambda: True
    node.subscriptions["/drop_box_position"](box_msg())
    running_pick(node)
    node.arrived = True
    for _ in range(8):
        node.timers[0]()
    assert coordinator._place.running
    node.homing_calls = 0
    node.gripper_calls.clear()
    fail_in_step(coordinator._place, reason)
    node.timers[0]()
    assert node.homing_calls == 1
    assert node.gripper_calls == ["open"]
    assert labels(node)[-1] == f"ERROR:{reason}"


def test_a_cube_never_seen_goes_home_at_once_from_the_start_call():
    node, _ = build()
    response = start(node)
    assert response.success is False and response.message == "ERROR:object_missing"
    assert node.homing_calls == 1 and node.gripper_calls == ["open"]


def test_an_unreachable_cube_goes_home():
    node, _ = build()
    node.refuse_moves = True
    node.subscriptions["/object_position"](cube_msg())
    assert start(node).message == "ERROR:ik_unreachable"
    assert node.homing_calls == 1


def test_a_move_that_never_arrives_goes_home():
    node, _ = build()
    running_pick(node)
    node.seconds = 100.0
    node.timers[0]()
    assert labels(node)[-1] == "ERROR:move_timeout"
    assert node.homing_calls == 1


def test_a_missing_drop_box_goes_home_after_the_lift():
    node, _ = build()
    node.is_object_held = lambda: True
    node.subscriptions["/object_position"](cube_msg())
    start(node)
    node.arrived = True
    for _ in range(8):
        node.timers[0]()
    assert labels(node)[-1] == "ERROR:box_missing"
    assert node.homing_calls == 1


def test_the_recovery_runs_once_and_blocks_a_new_start_until_the_arm_is_home():
    node, _ = build()
    running_pick(node)
    node.seconds = 100.0
    for _ in range(4):
        node.timers[0]()
    assert node.homing_calls == 1
    assert start(node).success is False
    node.at_homing = True
    node.timers[0]()
    node.subscriptions["/object_position"](cube_msg(stamp_s=100))
    assert start(node).success is True


def test_a_refused_homing_is_not_retried():
    node, _ = build()
    node.refuse_homing = True
    start(node)
    assert node.homing_calls == 1
    node.timers[0]()
    assert node.homing_calls == 1


def test_an_emergency_stop_does_not_go_home_and_refuses_every_start():
    node, coordinator = build()
    running_pick(node)
    coordinator.emergency_stop("hot_motor:elbow_flex:61")
    node.timers[0]()
    assert node.homing_calls == 0 and node.gripper_calls == []
    assert labels(node)[-1] == "EMERGENCY_STOP:hot_motor:elbow_flex:61"
    node.subscriptions["/object_position"](cube_msg(stamp_s=50))
    response = start(node)
    assert response.success is False and "restart the node" in response.message


def test_a_hot_motor_reported_on_the_topic_stops_the_cycle_through_the_monitor():
    node, _ = build()
    running_pick(node)
    from diagnostic_msgs.msg import DiagnosticArray, DiagnosticStatus, KeyValue

    status = DiagnosticStatus(name="elbow_flex", values=[KeyValue(key="temperature_c", value="61")])
    node.subscriptions["/motor_temperature"](DiagnosticArray(status=[status]))
    node.timers[1]()
    assert labels(node)[-1] == "EMERGENCY_STOP:hot_motor:elbow_flex:61"
    assert node.homing_calls == 0
