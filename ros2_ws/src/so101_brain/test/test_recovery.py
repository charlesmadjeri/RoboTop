from so101_brain.pick_machine import GoHome, Gripper
from so101_brain.recovery import Recovery


def test_begin_goes_home_then_opens_the_gripper_and_keeps_the_reason():
    recovery = Recovery(timeout_s=10.0)
    assert recovery.begin("object_missing", 1.0) == [GoHome(), Gripper(open=True)]
    assert recovery.running is True
    assert recovery.reason == "object_missing"


def test_the_recovery_ends_once_the_arm_is_at_homing():
    recovery = Recovery(timeout_s=10.0)
    recovery.begin("move_timeout", 1.0)
    recovery.step(at_homing=False, now_s=2.0)
    assert recovery.running is True
    recovery.step(at_homing=True, now_s=3.0)
    assert recovery.running is False
    assert recovery.timed_out is False


def test_the_recovery_ends_on_its_timeout_and_says_so():
    recovery = Recovery(timeout_s=10.0)
    recovery.begin("move_timeout", 1.0)
    recovery.step(at_homing=False, now_s=12.0)
    assert recovery.running is False
    assert recovery.timed_out is True


def test_a_refused_homing_ends_the_recovery_without_waiting():
    recovery = Recovery(timeout_s=10.0)
    recovery.begin("ik_unreachable", 1.0)
    recovery.home_refused()
    assert recovery.running is False


def test_reset_clears_the_run_and_the_reason():
    recovery = Recovery(timeout_s=10.0)
    recovery.begin("ik_unreachable", 1.0)
    recovery.reset()
    assert (recovery.running, recovery.reason) == (False, "")
