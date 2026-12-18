from types import SimpleNamespace

from so101_brain.button_markers import BUTTONS, button_marker
from so101_brain.rviz_buttons import ButtonPanel
from visualization_msgs.msg import InteractiveMarkerControl, InteractiveMarkerFeedback, Marker


class FakeClient:
    def __init__(self):
        self.calls = 0

    def call_async(self, request):
        self.calls += 1


def click(name, event=InteractiveMarkerFeedback.BUTTON_CLICK):
    return SimpleNamespace(marker_name=name, event_type=event)


def test_the_two_buttons_are_reset_and_pick_and_place_on_their_services():
    assert {(button.name, button.service) for button in BUTTONS} == {
        ("Reset", "/reset_scene"),
        ("Pick and place", "/start_pick"),
    }


def test_each_button_is_a_clickable_box_with_its_name_as_label():
    for button in BUTTONS:
        control = button_marker(button).controls[0]
        assert control.interaction_mode == InteractiveMarkerControl.BUTTON
        assert [marker.type for marker in control.markers] == [Marker.CUBE, Marker.TEXT_VIEW_FACING]
        assert control.markers[1].text == button.name


def test_clicking_a_button_calls_only_its_own_service_once():
    clients = {"Reset": FakeClient(), "Pick and place": FakeClient()}
    ButtonPanel(clients).on_feedback(click("Reset"))
    assert (clients["Reset"].calls, clients["Pick and place"].calls) == (1, 0)


def test_other_mouse_events_and_unknown_markers_call_nothing():
    clients = {"Reset": FakeClient()}
    panel = ButtonPanel(clients)
    panel.on_feedback(click("Reset", InteractiveMarkerFeedback.MOUSE_DOWN))
    panel.on_feedback(click("Other"))
    assert clients["Reset"].calls == 0
