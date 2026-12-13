import numpy as np
from so101_sim import SO101Sim

OPTICAL_FROM_MUJOCO = np.diag([1.0, -1.0, -1.0, 1.0])


class TagFrame:
    def __init__(self, seed: int):
        sim = SO101Sim(seed=seed)
        sim.connect()
        self.rgb = sim.render_camera()
        self.K = sim.get_camera_intrinsics()
        self.robot_from_camera = sim.get_camera_extrinsics() @ OPTICAL_FROM_MUJOCO
        self.places = {name: sim.data.body(name).xpos[:2].copy() for name in ("tag_0", "tag_1", "tag_2", "tag_3", "pickup_object", "drop_box")}
        sim.disconnect()
