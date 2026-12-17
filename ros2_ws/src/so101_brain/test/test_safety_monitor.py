from so101_brain.safety_monitor import ErrorReason, SafetyMonitor


def test_normal_temperatures_stay_safe():
    mon = SafetyMonitor(max_temp_c=60.0, temp_timeout_s=2.0, is_simulation=False)
    status = mon.update_temperatures({"shoulder_pan": 42.0, "gripper": 60.0}, now_s=1.0)
    assert status.emergency_stop is False
    assert status.disable_torque is False


def test_61_degrees_disables_torque_and_latches():
    mon = SafetyMonitor(max_temp_c=60.0, temp_timeout_s=2.0, is_simulation=True)
    status = mon.update_temperatures({"elbow_flex": 61.0}, now_s=1.0)
    assert status.emergency_stop is True
    assert status.disable_torque is True
    assert ErrorReason.OVER_TEMPERATURE.value in status.reason

    # Even if temperature drops back down, e-stop stays latched until manual restart
    later = mon.update_temperatures({"elbow_flex": 35.0}, now_s=2.0)
    assert later.emergency_stop is True
    assert later.disable_torque is False


def test_silent_temperature_topic_accepted_in_simulation():
    mon = SafetyMonitor(max_temp_c=60.0, temp_timeout_s=2.0, is_simulation=True)
    status = mon.check_timeout(now_s=100.0, start_time_s=0.0)
    assert status.emergency_stop is False
    assert status.disable_torque is False


def test_silent_temperature_topic_stops_real_arm_after_timeout():
    mon = SafetyMonitor(max_temp_c=60.0, temp_timeout_s=2.0, is_simulation=False)
    assert mon.check_timeout(now_s=1.5, start_time_s=0.0).emergency_stop is False

    status = mon.check_timeout(now_s=2.5, start_time_s=0.0)
    assert status.emergency_stop is True
    assert status.disable_torque is True
    assert ErrorReason.TEMP_TOPIC_TIMEOUT.value in status.reason


def test_temperature_message_resets_timeout_watchdog():
    mon = SafetyMonitor(max_temp_c=60.0, temp_timeout_s=2.0, is_simulation=False)
    assert mon.update_temperatures([40.0, 41.0], now_s=1.5).emergency_stop is False
    assert mon.check_timeout(now_s=3.0, start_time_s=0.0).emergency_stop is False
    assert mon.check_timeout(now_s=4.0, start_time_s=0.0).emergency_stop is True