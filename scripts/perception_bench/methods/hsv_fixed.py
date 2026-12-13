import numpy as np

from perception_bench.hsv import find_cube, find_drop_box


def make(empty: np.ndarray):
    return detect


def detect(rgb: np.ndarray) -> dict:
    return {"cube": find_cube(rgb), "box": find_drop_box(rgb)}
