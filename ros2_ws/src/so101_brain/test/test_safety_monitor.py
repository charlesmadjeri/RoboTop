from types import SimpleNamespace

from diagnostic_msgs.msg import DiagnosticArray, DiagnosticStatus, KeyValue
from so101_brain.safety_monitor import SafetyMonitor


class Future:
    def __init__(self, success):
        self._result = SimpleNamespace(success=success)

    def done(self):
        return True

    def result(self):
        return self._result


class FakeNode:
    def __init__(self, require_temperature=False, answers=(True,)):
        self.seconds = 0.0
        self.parameters = {"require_temperature": require_temperature}
        self.subscriptions, self.timers, self.errors, self.calls = {}, [], [], []
        self.answers = list(answers)
        self.service_ready = True

    def declare_parameter(self, name, default):
        return SimpleNamespace(value=self.parameters.setdefault(name, default))

    def create_client(self, _type, _name):
        return SimpleNamespace(service_is_ready=lambda: self.service_ready, call_async=self._call)

    def _call(self, request):
        self.calls.append(request.data)
        return Future(self.answers.pop(0) if len(self.answers) > 1 else self.answers[0])

    def create_subscription(self, _type, topic, callback, _depth):
        self.subscriptions[topic] = callback

    def create_timer(self, _period, callback):
        self.timers.append(callback)

    def get_clock(self):
        return SimpleNamespace(now=lambda: SimpleNamespace(nanoseconds=int(self.seconds * 1e9)))

    def get_logger(self):
        return SimpleNamespace(error=self.errors.append, info=lambda _m: None)


def temperatures(**celsius):
    msg = DiagnosticArray()
    for name, value in celsius.items():
        status = DiagnosticStatus(name=name)
        status.values = [KeyValue(key="temperature_c", value=str(value))]
        msg.status.append(status)
    return msg


def build(**kwargs):
    node = FakeNode(**kwargs)
    stops = []
    SafetyMonitor(node, stops.append)
    return node, stops


def test_a_motor_above_sixty_degrees_disables_the_torque_and_stops_the_cycle():
    node, stops = build()
    node.subscriptions["/motor_temperature"](temperatures(elbow_flex=61, gripper=30))
    node.timers[0]()
    assert node.calls == [False]
    assert stops == ["hot_motor:elbow_flex:61"]
    assert node.errors


def test_sixty_degrees_exactly_is_still_accepted():
    node, stops = build()
    node.subscriptions["/motor_temperature"](temperatures(elbow_flex=60))
    node.timers[0]()
    assert node.calls == [] and stops == []


def test_the_stop_is_reported_once_even_when_the_motor_stays_hot():
    node, stops = build()
    node.subscriptions["/motor_temperature"](temperatures(elbow_flex=61))
    for _ in range(5):
        node.timers[0]()
    assert len(stops) == 1


def test_the_torque_request_is_repeated_until_the_driver_confirms():
    node, _ = build(answers=(False, True))
    node.subscriptions["/motor_temperature"](temperatures(elbow_flex=61))
    node.timers[0]()
    node.seconds = 1.5
    node.timers[0]()
    node.seconds = 3.0
    node.timers[0]()
    node.seconds = 4.5
    node.timers[0]()
    assert node.calls == [False, False]


def test_the_request_waits_for_the_service_to_appear():
    node, _ = build()
    node.service_ready = False
    node.subscriptions["/motor_temperature"](temperatures(elbow_flex=61))
    node.timers[0]()
    assert node.calls == []
    node.service_ready = True
    node.seconds = 2.0
    node.timers[0]()
    assert node.calls == [False]


def test_a_silent_temperature_topic_stops_the_real_arm_after_the_timeout():
    node, stops = build(require_temperature=True)
    node.seconds = 4.0
    node.timers[0]()
    assert stops == []
    node.seconds = 6.0
    node.timers[0]()
    assert stops == ["temperature_silent"] and node.calls == [False]


def test_a_silent_temperature_topic_is_accepted_in_simulation():
    node, stops = build(require_temperature=False)
    node.seconds = 600.0
    node.timers[0]()
    assert stops == [] and node.calls == []
