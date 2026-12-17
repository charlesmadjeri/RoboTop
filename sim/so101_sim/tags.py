import mujoco
import numpy as np

TABLE_TAGS = ("tag_1", "tag_2", "tag_3")
FIXED_TAG = "tag_0"
PLATE_HALF = 0.0531
X_RANGE = (-0.10, 0.50)
Y_RANGE = (-0.40, 0.50)
MIN_GAP = 0.13
BASE_RADIUS = 0.13
FIRST_ROW = 200
MARGIN_PX = 12
MAX_TRIES = 2000
CORNERS = np.array([[-1.0, -1.0], [1.0, -1.0], [1.0, 1.0], [-1.0, 1.0]]) * PLATE_HALF


def has_tags(model: mujoco.MjModel) -> bool:
    return mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, FIXED_TAG) >= 0


def randomize_table_tags(model: mujoco.MjModel, data: mujoco.MjData, rng: np.random.Generator, size: tuple[int, int]) -> None:
    if not has_tags(model):
        return
    taken = [data.body(name).xpos[:2].copy() for name in ("pickup_object", "drop_box", FIXED_TAG)]
    camera = _Camera(model, data, size)
    for name in TABLE_TAGS:
        place = _free_place(rng, taken, camera)
        yaw = rng.uniform(-np.pi, np.pi)
        body = model.body(name)
        body.pos[:2] = place
        body.quat[:] = [np.cos(yaw / 2), 0.0, 0.0, np.sin(yaw / 2)]
        taken.append(place)
    mujoco.mj_forward(model, data)


class _Camera:
    def __init__(self, model: mujoco.MjModel, data: mujoco.MjData, size: tuple[int, int]):
        camera = model.camera("external_cam")
        self.width, self.height = size
        self.focal = (self.height / 2) / np.tan(np.radians(model.cam_fovy[camera.id]) / 2)
        self.position = data.cam_xpos[camera.id].copy()
        self.rotation = data.cam_xmat[camera.id].reshape(3, 3).copy()

    def sees(self, place: np.ndarray) -> bool:
        pixels = [self._pixel([*(place + corner), 0.0]) for corner in CORNERS * np.sqrt(2)]
        u, v = np.array(pixels).T
        inside = u.min() > MARGIN_PX and u.max() < self.width - MARGIN_PX and v.max() < self.height - MARGIN_PX
        return bool(inside and v.min() > FIRST_ROW * self.height / 480)

    def _pixel(self, point: list[float]) -> np.ndarray:
        x, y, z = self.rotation.T @ (np.array(point) - self.position)
        return np.array([self.width / 2 + self.focal * x / -z, self.height / 2 - self.focal * y / -z])


def _free_place(rng: np.random.Generator, taken: list[np.ndarray], camera: _Camera) -> np.ndarray:
    for _ in range(MAX_TRIES):
        place = np.array([rng.uniform(*X_RANGE), rng.uniform(*Y_RANGE)])
        free = np.linalg.norm(place) > BASE_RADIUS and all(np.linalg.norm(place - other) > MIN_GAP for other in taken)
        if free and camera.sees(place):
            return place
    raise RuntimeError("no free place left on the table for a tag")
