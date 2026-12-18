import xml.etree.ElementTree as ET
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1]


def test_the_plugin_file_declares_the_panel_the_rviz_config_loads():
    classes = ET.parse(PACKAGE / "plugins.xml").getroot().findall("class")
    assert [(c.get("name"), c.get("base_class_type")) for c in classes] == [
        ("so101_rviz_panel/ControlPanel", "rviz_common::Panel")
    ]


def test_the_panel_calls_the_reset_and_pick_services_and_shows_both_positions():
    source = (PACKAGE / "src" / "control_panel.cpp").read_text()
    for topic in ("/reset_scene", "/start_pick", "/object_position", "/drop_box_position"):
        assert f'"{topic}"' in source
