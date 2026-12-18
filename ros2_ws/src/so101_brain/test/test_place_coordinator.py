from types import SimpleNamespace

from test_pick_coordinator import build, cube_msg, tick


def box_msg(x=0.1, y=-0.2, stamp_s=10, frame="world"):
    msg = cube_msg(x, y, stamp_s, frame)
    msg.pose.position.z = 0.0
    return msg


def start(node):
    return node.services["/start_pick"](None, SimpleNamespace(success=None, message=""))


def labels(node):
    return [message.data for message in node.published]


def run_cycle(node, ticks):
    node.is_object_held = lambda: True
    node.subscriptions["/object_position"](cube_msg())
    node.subscriptions["/drop_box_position"](box_msg())
    start(node)
    node.arrived = True
    for _ in range(ticks):
        tick(node)
        node.at_homing = node.homing_calls > 0


def test_the_cycle_runs_from_start_to_idle_in_order():
    node, coordinator = build()
    run_cycle(node, 17)
    seen = labels(node)
    assert seen[-1] == "IDLE"
    assert seen.index("LIFT") < seen.index("TRANSPORT") < seen.index("DESCEND_BOX") < seen.index("RELEASE")
    assert seen.index("RELEASE") < seen.index("ASCEND") < seen.index("HOMING")
    assert node.homing_calls == 1
    assert not coordinator._place.running


def test_a_box_in_another_frame_is_ignored_and_the_place_ends_in_box_missing():
    node, _ = build()
    node.is_object_held = lambda: True
    node.subscriptions["/object_position"](cube_msg())
    node.subscriptions["/drop_box_position"](box_msg(frame="camera"))
    start(node)
    node.arrived = True
    for _ in range(9):
        tick(node)
    assert labels(node)[-1] == "ERROR:box_missing"
    assert node.warnings


def test_a_second_start_is_refused_while_the_arm_carries_the_cube():
    node, coordinator = build()
    run_cycle(node, 9)
    assert coordinator._place.running
    assert start(node).success is False


def test_a_refused_homing_ends_in_homing_refused():
    node, _ = build()
    node.refuse_homing = True
    run_cycle(node, 17)
    assert labels(node)[-1] == "ERROR:homing_refused"


def test_a_cube_left_on_the_table_sends_the_arm_back_to_pick_it_again():
    node, _ = build()
    node.is_object_held = lambda: True
    node.subscriptions["/object_position"](cube_msg())
    node.subscriptions["/drop_box_position"](box_msg())
    start(node)
    node.arrived = True
    for _ in range(40):
        if labels(node)[-1] == "VERIFY_CARRY":
            break
        tick(node)
    node.subscriptions["/object_position"](cube_msg(stamp_s=node.seconds + 1))
    tick(node)
    seen = labels(node)
    assert seen[seen.index("VERIFY_CARRY") + 1] == "APPROACH"
    assert not any(label.startswith("ERROR") for label in seen)
