import mujoco
import numpy as np

from so101_sim.tags import FIXED_TAG, has_tags

CLEAR_OF_TAG_M = 0.1
SETTLE_STEPS = 200


def place_cube_at_random(
    model: mujoco.MjModel,
    data: mujoco.MjData,
    rng: np.random.Generator,
    radius_range: tuple[float, float],
    angle_range_deg: tuple[float, float],
) -> None:
    tag = model.body(FIXED_TAG).pos[:2] if has_tags(model) else np.full(2, np.inf)
    while True:
        r = rng.uniform(*radius_range)
        a = np.radians(rng.uniform(*angle_range_deg))
        place = np.array([r * np.cos(a), r * np.sin(a)])
        if np.linalg.norm(place - tag) > CLEAR_OF_TAG_M:
            break
    yaw = rng.uniform(0, np.pi / 2)
    address = model.joint("pickup_object_free").qposadr[0]
    data.qpos[address : address + 3] = [*place, 0.03]
    data.qpos[address + 3 : address + 7] = [np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)]
    data.qvel[:] = 0
    for _ in range(SETTLE_STEPS):
        mujoco.mj_step(model, data)
