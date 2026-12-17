from __future__ import annotations

from collections.abc import Callable

from diagnostic_msgs.msg import DiagnosticArray
from std_srvs.srv import SetBool

from so101_brain.temperature_watch import TemperatureWatch

CHECK_PERIOD_S = 0.1
RETRY_PERIOD_S = 1.0
TEMPERATURE_KEY = "temperature_c"


class SafetyMonitor:
    def __init__(self, node, on_stop: Callable[[str], None]):
        self._node = node
        self._on_stop = on_stop
        self._watch = TemperatureWatch(
            limit_c=node.declare_parameter("max_motor_temp_c", 60.0).value,
            timeout_s=node.declare_parameter("temperature_timeout_s", 5.0).value,
            required=node.declare_parameter("require_temperature", False).value,
            start_s=self._now_s(),
        )
        self.reason = ""
        self.torque_off = False
        self._pending = None
        self._last_try_s = float("-inf")
        self._client = node.create_client(SetBool, "/set_torque")
        node.create_subscription(DiagnosticArray, "/motor_temperature", self._cb_temperature, 10)
        node.create_timer(CHECK_PERIOD_S, self._tick)

    def _now_s(self) -> float:
        return self._node.get_clock().now().nanoseconds * 1e-9

    def _cb_temperature(self, msg: DiagnosticArray):
        readings = {
            status.name: float(entry.value)
            for status in msg.status
            for entry in status.values
            if entry.key == TEMPERATURE_KEY
        }
        self._watch.update(readings, self._now_s())

    def _tick(self):
        now_s = self._now_s()
        if not self.reason:
            verdict = self._watch.verdict(now_s)
            if verdict is None:
                return
            self.reason = verdict
            self._node.get_logger().error(f"Emergency stop: {verdict}")
            self._on_stop(verdict)
        if not self.torque_off:
            self._request_torque_off(now_s)

    def _request_torque_off(self, now_s: float):
        if self._pending is not None:
            if not self._pending.done():
                return
            result = self._pending.result()
            self._pending = None
            self.torque_off = bool(result is not None and result.success)
            if self.torque_off:
                self._node.get_logger().info("Torque disabled after the emergency stop.")
                return
        if now_s - self._last_try_s < RETRY_PERIOD_S:
            return
        self._last_try_s = now_s
        if self._client.service_is_ready():
            self._pending = self._client.call_async(SetBool.Request(data=False))
