from pathlib import Path

import yaml

RVIZ_CONFIG = Path(__file__).resolve().parents[3] / "so101.rviz"
POSE_CLASS = "rviz_default_plugins/Pose"


def class_displays(node, display_class):
    if isinstance(node, dict):
        if node.get("Class") == display_class:
            yield node
        for value in node.values():
            yield from class_displays(value, display_class)
    elif isinstance(node, list):
        for item in node:
            yield from class_displays(item, display_class)


def test_rviz_config_shows_the_end_effector_pose_topic_enabled():
    config = yaml.safe_load(RVIZ_CONFIG.read_text())
    displays = [d for d in class_displays(config, POSE_CLASS) if d.get("Topic", {}).get("Value") == "/end_effector_pose"]
    assert len(displays) == 1
    assert displays[0]["Enabled"] is True
    assert displays[0]["Name"] == "End effector pose"


def test_rviz_config_shows_the_button_markers_on_their_topic():
    config = yaml.safe_load(RVIZ_CONFIG.read_text())
    displays = list(class_displays(config, "rviz_default_plugins/InteractiveMarkers"))
    assert [d["Interactive Markers Namespace"] for d in displays] == ["/rviz_buttons"]
    assert displays[0]["Enabled"] is True
