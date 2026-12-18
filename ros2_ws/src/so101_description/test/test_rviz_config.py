from pathlib import Path

import yaml

RVIZ_CONFIG = Path(__file__).resolve().parents[3] / "so101.rviz"
POSE_CLASS = "rviz_default_plugins/Pose"


def pose_displays(node):
    if isinstance(node, dict):
        if node.get("Class") == POSE_CLASS:
            yield node
        for value in node.values():
            yield from pose_displays(value)
    elif isinstance(node, list):
        for item in node:
            yield from pose_displays(item)


def test_rviz_config_shows_the_end_effector_pose_topic_enabled():
    config = yaml.safe_load(RVIZ_CONFIG.read_text())
    displays = [d for d in pose_displays(config) if d.get("Topic", {}).get("Value") == "/end_effector_pose"]
    assert len(displays) == 1
    assert displays[0]["Enabled"] is True
    assert displays[0]["Name"] == "End effector pose"
