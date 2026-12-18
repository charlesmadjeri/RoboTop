from types import SimpleNamespace

import pytest
from geometry_msgs.msg import PoseStamped
from so101_brain.pick_coordinator import PickCoordinator
from so101_brain.pick_machine import State


class FakeNode:
    def __init__(self, homing=True):
        self.has_homing_pose = homing
        self.gripper_settled = True
        self.moves, self.gripper_calls, self.published, self.warnings = [], [], [], []
        self.parameters, self.services, self.subscriptions, self.timers = {}, {}, {}, []
        self.seconds = 10.0
        self.refuse_moves = False
        self.arrived = False
        self.at_homing = False
        self.refuse_homing = False
        self.homing_calls = 0

    def declare_parameter(self, name, default):
        if name in self.parameters:
            raise ValueError(f"Parameter(s) already declared: ['{name}']")
        self.parameters[name] = default
        return SimpleNamespace(value=default)

    def create_publisher(self, _type, _topic, _qos):
        return SimpleNamespace(publish=self.published.append)

    def create_subscription(self, _type, topic, callback, _depth):
        self.subscriptions[topic] = callback

    def create_service(self, _type, name, callback):
        self.services[name] = callback

    def create_client(self, _type, _name):
        return SimpleNamespace(service_is_ready=lambda: False, call_async=lambda _request: None)

    def create_timer(self, _period, callback):
        self.timers.append(callback)

    def get_clock(self):
        return SimpleNamespace(now=lambda: SimpleNamespace(nanoseconds=int(self.seconds * 1e9)))

    def get_logger(self):
        return SimpleNamespace(info=lambda _m: None, warn=self.warnings.append, error=self.warnings.append)

    def arm_arrived(self):
        return self.arrived

    def is_object_held(self):
        return False

    def is_at_homing(self):
        return self.at_homing

    def go_to_homing(self):
        self.homing_calls += 1
        return not self.refuse_homing

    def move_tcp(self, target, roll):
        self.moves.append((target, roll))
        return not self.refuse_moves

    def open_gripper(self):
        self.gripper_calls.append("open")

    def close_gripper(self):
        self.gripper_calls.append("close")


def cube_msg(x=0.2, y=0.05, stamp_s=10, frame="world"):
    msg = PoseStamped()
    msg.header.frame_id = frame
    msg.header.stamp.sec = stamp_s
    msg.pose.position.x, msg.pose.position.y, msg.pose.position.z = x, y, 0.025
    return msg


def tick(node):
    if node.published and node.published[-1].data == "VERIFY":
        node.subscriptions["/object_position"](cube_msg(x=0.5, y=0.5, stamp_s=node.seconds + 1))
    node.timers[0]()


def build(homing=True):
    node = FakeNode(homing)
    coordinator = PickCoordinator(node, (-1.0, 1.0))
    return node, coordinator


def start(node):
    return node.services["/start_pick"](None, SimpleNamespace(success=None, message=""))


def test_every_parameter_is_declared_once():
    node, _ = build()
    assert {"move_timeout_s", "hover_height_m", "max_attempts"} <= set(node.parameters)


def test_the_state_topic_starts_idle():
    node, _ = build()
    assert node.published[-1].data == "IDLE"


def test_start_goes_above_the_cube_and_publishes_the_state():
    node, _ = build()
    node.subscriptions["/object_position"](cube_msg())
    response = start(node)
    assert response.success is True and response.message == "APPROACH"
    assert node.moves == [([0.2, 0.05, 0.08], 0.0)]
    assert node.gripper_calls == ["open"]
    assert node.published[-1].data == "APPROACH"


def test_a_second_start_is_refused_while_a_cycle_runs():
    node, _ = build()
    node.subscriptions["/object_position"](cube_msg())
    start(node)
    assert start(node).success is False


def test_start_is_refused_before_the_homing_pose_is_captured():
    node, _ = build(homing=False)
    response = start(node)
    assert response.success is False and "homing" in response.message


def test_a_cube_in_another_frame_is_ignored_so_the_cycle_finds_nothing():
    node, _ = build()
    node.subscriptions["/object_position"](cube_msg(frame="camera"))
    response = start(node)
    assert response.success is False and response.message == "ERROR:object_missing"
    assert node.warnings


def test_an_unreachable_cube_stops_the_cycle_with_ik_unreachable():
    node, _ = build()
    node.subscriptions["/object_position"](cube_msg())
    node.refuse_moves = True
    assert start(node).message == "ERROR:ik_unreachable"


def test_a_cube_older_than_the_limit_is_refused_as_stale():
    node, _ = build()
    node.subscriptions["/object_position"](cube_msg(stamp_s=5))
    assert start(node).message == "ERROR:object_stale"


def test_the_timer_moves_the_cycle_forward_and_a_new_start_is_allowed_after_an_error():
    node, coordinator = build()
    node.subscriptions["/object_position"](cube_msg())
    start(node)
    node.arrived = True
    node.timers[0]()
    assert node.moves[-1] == ([0.2, 0.05, 0.02], 0.0)
    node.seconds = 100.0
    node.timers[0]()
    assert coordinator._machine.state == State.ERROR
    node.at_homing = True
    node.timers[0]()
    node.subscriptions["/object_position"](cube_msg(stamp_s=100))
    assert start(node).success is True
