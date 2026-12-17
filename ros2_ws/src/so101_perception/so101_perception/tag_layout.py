import numpy as np

from so101_perception.markers import TAG_SIDE_M

REFERENCE_XY = (0.28, 0.20)
REFERENCE_YAW = 0.0
TAG_PLANE_Z = 0.0008


def reference_in_robot() -> np.ndarray:
    pose = np.eye(4)
    c, s = np.cos(REFERENCE_YAW), np.sin(REFERENCE_YAW)
    pose[:2, :2] = [[c, -s], [s, c]]
    pose[:3, 3] = [*REFERENCE_XY, TAG_PLANE_Z]
    return pose


def tag_corners() -> np.ndarray:
    half = TAG_SIDE_M / 2
    return np.array([[-half, half, 0.0], [half, half, 0.0], [half, -half, 0.0], [-half, -half, 0.0]])
