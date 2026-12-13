import json
from pathlib import Path

import cv2
import mujoco
import numpy as np
from so101_sim import SO101Sim

from so101_perception.projection import CUBE_MARKER_HEIGHT, DROP_BOX_MARKER_HEIGHT

DATA = Path(__file__).parent / "data"
OPTICAL_FROM_MUJOCO = np.diag([1.0, -1.0, -1.0, 1.0])
CUBE_PLACE = (0.25, 0.05)
OTHER_CUBE_PLACE = (0.20, 0.12)
BOX_PLACE = (0.05, 0.25)
FAR = (5.0, 5.0)
DIM_FACTOR = 0.35
SCENES = {
    "both": (CUBE_PLACE, BOX_PLACE),
    "both_other_pose": (OTHER_CUBE_PLACE, BOX_PLACE),
    "cube_only": (CUBE_PLACE, FAR),
    "box_only": (FAR, BOX_PLACE),
    "empty": (FAR, FAR),
}


def pixel_of(sim, K, robot_from_camera, point):
    in_camera = np.linalg.inv(robot_from_camera) @ np.append(point, 1.0)
    projected = K @ in_camera[:3]
    return (projected[:2] / projected[2]).tolist()


def render(sim, cube, box):
    address = sim.model.joint("pickup_object_free").qposadr[0]
    sim.data.qpos[address : address + 7] = [*cube, 0.025, 1.0, 0.0, 0.0, 0.0]
    sim.model.body("drop_box").pos[:2] = box
    mujoco.mj_forward(sim.model, sim.data)
    return sim.render_camera()


def truth(sim, K, robot_from_camera, cube, box):
    visible = lambda place: place != FAR
    return {
        "cube": pixel_of(sim, K, robot_from_camera, [*cube, CUBE_MARKER_HEIGHT]) if visible(cube) else None,
        "box": pixel_of(sim, K, robot_from_camera, [*box, DROP_BOX_MARKER_HEIGHT]) if visible(box) else None,
    }


def write_image(name, rgb):
    cv2.imwrite(str(DATA / f"{name}.png"), cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))


def main():
    sim = SO101Sim(seed=0)
    sim.connect()
    K = sim.get_camera_intrinsics()
    robot_from_camera = sim.get_camera_extrinsics() @ OPTICAL_FROM_MUJOCO
    expected = {}
    for name, (cube, box) in SCENES.items():
        write_image(name, render(sim, cube, box))
        expected[name] = truth(sim, K, robot_from_camera, cube, box)
    both = render(sim, CUBE_PLACE, BOX_PLACE)
    write_image("dim_light", (both * DIM_FACTOR).astype(np.uint8))
    expected["dim_light"] = expected["both"]
    camera = {"K": K.tolist(), "T_world_camera": robot_from_camera.tolist(), "width": sim.camera_width, "height": sim.camera_height}
    (DATA / "camera.json").write_text(json.dumps(camera, indent=2))
    (DATA / "expected.json").write_text(json.dumps(expected, indent=2))
    sim.disconnect()


if __name__ == "__main__":
    main()
