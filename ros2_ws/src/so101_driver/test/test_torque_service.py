from types import SimpleNamespace

import fake_arm
import pytest
from lerobot.robots.so_follower import SO101Follower, SO101FollowerConfig
from so101_driver.torque_service import handle_set_torque


def reply():
    return SimpleNamespace(success=None, message="")


@pytest.fixture
def robot(tmp_path, monkeypatch):
    fake_arm.write_calibration(tmp_path)
    bus = fake_arm.install(monkeypatch, fake_arm.calibrated_bus())
    arm = SO101Follower(SO101FollowerConfig(port="/dev/fake", id="fake_arm", calibration_dir=tmp_path, use_radians=True))
    arm.connect(calibrate=False)
    yield arm, bus
    bus.silent.clear()
    if arm.is_connected:
        arm.disconnect()


def torque_flags(bus):
    return {motor["torque_enable"] for motor in bus.registers.values()}


def test_disabling_releases_every_motor(robot):
    arm, bus = robot
    for motor in bus.registers.values():
        motor["torque_enable"] = 1
    response = handle_set_torque(arm, SimpleNamespace(data=False), reply())
    assert response.success is True
    assert torque_flags(bus) == {0}


def test_enabling_holds_the_present_position(robot):
    arm, bus = robot
    bus.registers[2]["present_position"] = 1500
    response = handle_set_torque(arm, SimpleNamespace(data=True), reply())
    assert response.success is True
    assert torque_flags(bus) == {1}
    assert bus.registers[2]["goal_position"] == 1500


def test_a_bus_error_is_reported_not_raised(robot):
    arm, bus = robot
    bus.silent.add(4)
    response = handle_set_torque(arm, SimpleNamespace(data=False), reply())
    assert response.success is False
    assert "torque not changed" in response.message


def test_the_simulation_has_no_torque():
    response = handle_set_torque(SimpleNamespace(), SimpleNamespace(data=False), reply())
    assert response.success is False
    assert response.message == "no torque on the simulation"
