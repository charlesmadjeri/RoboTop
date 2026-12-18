from types import SimpleNamespace

from so101_driver.scene_reset import handle_reset_scene


def test_reset_respawns_the_cube_once_and_reports_success():
    calls = []
    robot = SimpleNamespace(randomize_object=lambda: calls.append("respawn"))
    response = handle_reset_scene(robot, None, SimpleNamespace(success=None, message=""))
    assert calls == ["respawn"]
    assert response.success is True
