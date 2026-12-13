import numpy as np

from so101_perception.markers import REFERENCE_ID
from so101_perception.table_tags import camera_pose_from_reference, detect_tags, side_error

SMOOTHING = 0.3


def blend(old: np.ndarray, new: np.ndarray, weight: float) -> np.ndarray:
    mixed = (1 - weight) * old + weight * new
    u, _, vt = np.linalg.svd(mixed[:3, :3])
    mixed[:3, :3] = u @ vt
    mixed[3] = [0.0, 0.0, 0.0, 1.0]
    return mixed


class TagCameraPose:
    def __init__(self, smoothing: float = SMOOTHING):
        self._smoothing = smoothing
        self._pose: np.ndarray | None = None
        self.tags: dict[int, np.ndarray] = {}
        self.side_error: float | None = None

    def observe(self, rgb: np.ndarray, K: np.ndarray) -> None:
        self.tags = detect_tags(rgb)
        corners = self.tags.get(REFERENCE_ID)
        pose = None if corners is None else camera_pose_from_reference(corners, K)
        if pose is None:
            return
        self._pose = pose if self._pose is None else blend(self._pose, pose, self._smoothing)
        self.side_error = side_error(self.tags, K, self._pose)

    def __call__(self) -> np.ndarray | None:
        return self._pose
