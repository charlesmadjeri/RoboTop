from so101_brain.temperature_watch import TemperatureWatch


def test_a_reading_of_61_gives_hot_motor_with_joint_and_value():
    watch = TemperatureWatch(limit_c=60, timeout_s=5, required=True, start_s=0.0)
    watch.update({"elbow_flex": 61}, now_s=1.0)
    assert watch.verdict(now_s=1.0) == "hot_motor:elbow_flex:61"


def test_a_reading_of_exactly_60_is_not_hot():
    watch = TemperatureWatch(limit_c=60, timeout_s=5, required=True, start_s=0.0)
    watch.update({"elbow_flex": 60}, now_s=1.0)
    assert watch.verdict(now_s=1.0) is None


def test_the_hottest_joint_is_named_when_two_are_hot():
    watch = TemperatureWatch(limit_c=60, timeout_s=5, required=True, start_s=0.0)
    watch.update({"shoulder_pan": 62, "elbow_flex": 71, "wrist_roll": 40}, now_s=1.0)
    assert watch.verdict(now_s=1.0) == "hot_motor:elbow_flex:71"


def test_silence_with_required_gives_temperature_silent_only_after_timeout():
    watch = TemperatureWatch(limit_c=60, timeout_s=5, required=True, start_s=0.0)
    watch.update({"elbow_flex": 30}, now_s=1.0)
    assert watch.verdict(now_s=6.0) is None
    assert watch.verdict(now_s=6.5) == "temperature_silent"


def test_silence_of_exactly_the_timeout_is_not_yet_silent():
    watch = TemperatureWatch(limit_c=60, timeout_s=5, required=True, start_s=0.0)
    watch.update({"elbow_flex": 30}, now_s=1.0)
    assert watch.verdict(now_s=6.0) is None


def test_silence_without_required_is_never_reported():
    watch = TemperatureWatch(limit_c=60, timeout_s=5, required=False, start_s=0.0)
    assert watch.verdict(now_s=1000.0) is None
    watch.update({"elbow_flex": 30}, now_s=1.0)
    assert watch.verdict(now_s=1000.0) is None


def test_a_late_reading_resets_the_silence():
    watch = TemperatureWatch(limit_c=60, timeout_s=5, required=True, start_s=0.0)
    watch.update({"elbow_flex": 30}, now_s=4.0)
    assert watch.verdict(now_s=8.0) is None
    watch.update({"elbow_flex": 31}, now_s=8.0)
    assert watch.verdict(now_s=12.0) is None
    assert watch.verdict(now_s=13.5) == "temperature_silent"


def test_a_reading_never_received_counts_silence_from_start_s():
    watch = TemperatureWatch(limit_c=60, timeout_s=5, required=True, start_s=2.0)
    assert watch.verdict(now_s=7.0) is None
    assert watch.verdict(now_s=7.5) == "temperature_silent"


def test_an_overheat_wins_over_silence():
    watch = TemperatureWatch(limit_c=60, timeout_s=5, required=True, start_s=0.0)
    watch.update({"elbow_flex": 75}, now_s=1.0)
    assert watch.verdict(now_s=100.0) == "hot_motor:elbow_flex:75"
