from diagnostic_msgs.msg import DiagnosticArray, DiagnosticStatus, KeyValue


def read_temperatures(robot) -> dict[str, int]:
    return {name: int(value) for name, value in robot.bus.sync_read("Present_Temperature").items()}


def to_diagnostics(readings: dict[str, int], stamp) -> DiagnosticArray:
    message = DiagnosticArray()
    message.header.stamp = stamp
    for name, celsius in readings.items():
        status = DiagnosticStatus(level=DiagnosticStatus.OK, name=name, message=f"{celsius} C")
        status.values = [KeyValue(key="temperature_c", value=str(celsius))]
        message.status.append(status)
    return message


class TemperaturePublisher:
    def __init__(self, node, robot, hz: float):
        self._node = node
        self._robot = robot
        self._publisher = node.create_publisher(DiagnosticArray, "/motor_temperature", 10)
        node.create_timer(1.0 / hz, self._publish)

    def _publish(self):
        try:
            readings = read_temperatures(self._robot)
        except Exception as error:
            self._node.get_logger().warn(f"Temperature read failed: {error}")
            return
        self._publisher.publish(to_diagnostics(readings, self._node.get_clock().now().to_msg()))
