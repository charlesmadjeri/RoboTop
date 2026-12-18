from dataclasses import dataclass

from visualization_msgs.msg import InteractiveMarker, InteractiveMarkerControl, Marker

FRAME = "world"
BUTTON_SIZE = (0.06, 0.10, 0.02)
LABEL_HEIGHT_M = 0.04
LABEL_SCALE_M = 0.03


@dataclass(frozen=True)
class Button:
    name: str
    service: str
    position: tuple[float, float, float]
    color: tuple[float, float, float]


BUTTONS = (
    Button("Reset", "/reset_scene", (-0.12, 0.065, 0.02), (0.9, 0.6, 0.1)),
    Button("Pick and place", "/start_pick", (-0.12, -0.065, 0.02), (0.2, 0.7, 0.3)),
)


def _shape(button):
    marker = Marker(type=Marker.CUBE)
    marker.scale.x, marker.scale.y, marker.scale.z = BUTTON_SIZE
    marker.color.r, marker.color.g, marker.color.b = button.color
    marker.color.a = 1.0
    return marker


def _label(button):
    marker = Marker(type=Marker.TEXT_VIEW_FACING, text=button.name)
    marker.pose.position.z = LABEL_HEIGHT_M
    marker.scale.z = LABEL_SCALE_M
    marker.color.r = marker.color.g = marker.color.b = marker.color.a = 1.0
    return marker


def button_marker(button):
    interactive = InteractiveMarker()
    interactive.header.frame_id = FRAME
    interactive.name = button.name
    interactive.pose.position.x, interactive.pose.position.y, interactive.pose.position.z = button.position
    interactive.pose.orientation.w = 1.0
    control = InteractiveMarkerControl(interaction_mode=InteractiveMarkerControl.BUTTON, always_visible=True)
    control.markers = [_shape(button), _label(button)]
    interactive.controls = [control]
    return interactive
