from dataclasses import dataclass

import numpy as np

from so101_perception.detection import Pixel, find_markers
from so101_perception.markers import BOX_ID, CUBE_ID


@dataclass(frozen=True)
class Detection:
    cube: Pixel | None
    box: Pixel | None


def detect(rgb: np.ndarray) -> Detection:
    found = find_markers(rgb)
    return Detection(found.get(CUBE_ID), found.get(BOX_ID))


def detect_cube(rgb: np.ndarray) -> Pixel | None:
    return detect(rgb).cube
