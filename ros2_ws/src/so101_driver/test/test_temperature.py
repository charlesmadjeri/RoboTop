from types import SimpleNamespace

import fake_arm
import pytest
from builtin_interfaces.msg import Time
from lerobot.robots.so_follower import SO101Follower, SO101FollowerConfig
from so101_driver.joint_codec import JOINT_NAMES
from so101_driver.temperature import TemperaturePublisher, read_temperatures, to_diagnostics

HOT_MOTOR_ID = 3


@pytest.fixture
def robot(tmp_path, monkeypatch):
    fake_arm.write_calibration(tmp_path)
    bus = fake_arm.calibrated_bus()
    bus.registers[HOT_MOTOR_ID]["present_temperature"] = 61
    fake_arm.install(monkeypatch, bus)
    arm = SO101Follower(SO101FollowerConfig(port="/dev/fake", id="fake_arm", calibration_dir=tmp_path, use_radians=True))
    arm.connect(calibrate=False)
    yield arm, bus
    bus.silent.clear()
    if arm.is_connected:
        arm.disconnect()


def test_each_joint_reports_its_own_temperature(robot):
    arm, _ = robot
    readings = read_temperatures(arm)
    assert readings[JOINT_NAMES[HOT_MOTOR_ID - 1]] == 61
    assert [value for name, value in readings.items() if name != JOINT_NAMES[HOT_MOTOR_ID - 1]] == [30] * 5


def test_diagnostics_carry_the_temperature_of_each_joint():
    message = to_diagnostics({"elbow_flex": 61, "gripper": 30}, Time(sec=5))
    values = {status.name: status.values[0].value for status in message.status}
    assert values == {"elbow_flex": "61", "gripper": "30"}
    assert message.header.stamp.sec == 5


def test_a_silent_motor_makes_the_read_fail(robot):
    arm, bus = robot
    bus.silent.add(HOT_MOTOR_ID)
    with pytest.raises(Exception):
        read_temperatures(arm)


class StubNode:
    def __init__(self):
        self.published = []
        self.warnings = []
        self.timer_callback = None

    def create_publisher(self, _type, _topic, _depth):
        return SimpleNamespace(publish=self.published.append)

    def create_timer(self, _period, callback):
        self.timer_callback = callback

    def get_logger(self):
        return SimpleNamespace(warn=self.warnings.append)

    def get_clock(self):
        return SimpleNamespace(now=lambda: SimpleNamespace(to_msg=lambda: Time(sec=1)))


def test_the_publisher_sends_one_message_per_tick(robot):
    node = StubNode()
    TemperaturePublisher(node, robot[0], 1.0)
    node.timer_callback()
    assert len(node.published) == 1
    assert {status.name for status in node.published[0].status} == set(JOINT_NAMES)


def test_the_publisher_skips_a_failed_read_and_warns(robot):
    arm, bus = robot
    node = StubNode()
    TemperaturePublisher(node, arm, 1.0)
    bus.silent.add(HOT_MOTOR_ID)
    node.timer_callback()
    assert node.published == []
    assert len(node.warnings) == 1
