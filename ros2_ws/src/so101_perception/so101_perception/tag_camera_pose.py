import numpy as np

from so101_perception.markers import REFERENCE_ID
from so101_perception.table_tags import camera_pose_from_reference, detect_tags, side_error

SMOOTHING = 0.3
TAG_HOLD_FRAMES = 30


def blend(old: np.ndarray, new: np.ndarray, weight: float) -> np.ndarray:
    mixed = (1 - weight) * old + weight * new
    u, _, vt = np.linalg.svd(mixed[:3, :3])
    mixed[:3, :3] = u @ vt
    mixed[3] = [0.0, 0.0, 0.0, 1.0]
    return mixed


class TagCameraPose:
    def __init__(self, smoothing: float = SMOOTHING, hold_frames: int = TAG_HOLD_FRAMES):
        self._smoothing = smoothing
        self._hold_frames = hold_frames
        self._ages: dict[int, int] = {}
        self._pose: np.ndarray | None = None
        self.tags: dict[int, np.ndarray] = {}
        self.side_error: float | None = None

    def observe(self, rgb: np.ndarray, K: np.ndarray) -> None:
        seen = detect_tags(rgb)
        self._hold(seen)
        corners = seen.get(REFERENCE_ID)
        pose = None if corners is None else camera_pose_from_reference(corners, K)
        if pose is None:
            return
        self._pose = pose if self._pose is None else blend(self._pose, pose, self._smoothing)
        self.side_error = side_error(self.tags, K, self._pose)

    def __call__(self) -> np.ndarray | None:
        return self._pose

    def _hold(self, seen: dict[int, np.ndarray]) -> None:
        self._ages = {marker_id: age + 1 for marker_id, age in self._ages.items() if age + 1 <= self._hold_frames}
        for marker_id, corners in seen.items():
            self._ages[marker_id] = 0
            self.tags[marker_id] = corners
        self.tags = {marker_id: corners for marker_id, corners in self.tags.items() if marker_id in self._ages}
