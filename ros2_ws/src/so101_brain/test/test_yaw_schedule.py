import math

from so101_brain.yaw_schedule import wrist_roll_for_attempt

WIDE_LOW = -math.pi
WIDE_HIGH = math.pi


def test_attempt_zero_gives_neutral_roll_of_zero_radians():
    assert wrist_roll_for_attempt(0, 20.0, WIDE_LOW, WIDE_HIGH) == 0.0


def test_ten_attempts_at_step_twenty_give_nine_distinct_rolls():
    rolls = {wrist_roll_for_attempt(a, 20.0, WIDE_LOW, WIDE_HIGH) for a in range(10)}
    assert len(rolls) == 9


def test_attempt_nine_at_step_twenty_wraps_to_zero_like_attempt_zero():
    assert wrist_roll_for_attempt(9, 20.0, WIDE_LOW, WIDE_HIGH) == 0.0


def test_roll_wraps_modulo_ninety_degrees():
    assert math.isclose(
        wrist_roll_for_attempt(5, 20.0, WIDE_LOW, WIDE_HIGH),
        math.radians(10.0),
    )


def test_roll_is_radians_of_attempt_times_step_within_the_period():
    assert math.isclose(
        wrist_roll_for_attempt(2, 15.0, WIDE_LOW, WIDE_HIGH),
        math.radians(30.0),
    )


def test_roll_is_clamped_to_the_high_limit_when_limits_are_narrow():
    assert wrist_roll_for_attempt(4, 20.0, -0.1, 0.2) == 0.2


def test_roll_is_clamped_to_the_low_limit_when_limits_are_narrow():
    assert wrist_roll_for_attempt(1, 1.0, 0.05, 0.2) == 0.05


def test_roll_stays_within_narrow_limits_for_every_attempt():
    for attempt in range(40):
        roll = wrist_roll_for_attempt(attempt, 20.0, -0.1, 0.2)
        assert -0.1 <= roll <= 0.2
