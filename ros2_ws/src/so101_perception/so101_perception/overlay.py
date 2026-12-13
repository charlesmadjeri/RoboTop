import cv2
import numpy as np

from so101_perception.detector import Detection
from so101_perception.markers import REFERENCE_ID

GREEN = (0, 220, 0)
YELLOW = (255, 220, 0)
RED = (255, 40, 40)
ORANGE = (255, 140, 0)
RADIUS = 10


def status_line(has_pose: bool, side_error: float | None) -> str:
    if not has_pose:
        return "camera pose: reference tag 0 not seen"
    check = "no table tag to check" if side_error is None else f"table tag side error {side_error * 1000:.1f} mm"
    return f"camera pose from tag 0, {check}"


def draw_overlay(rgb: np.ndarray, detection: Detection, tags: dict[int, np.ndarray], status: str) -> np.ndarray:
    canvas = rgb.copy()
    for marker_id, corners in tags.items():
        color = YELLOW if marker_id == REFERENCE_ID else GREEN
        cv2.polylines(canvas, [corners.astype(np.int32)], True, color, 2)
        _label(canvas, f"tag {marker_id}", corners.mean(axis=0), color)
    for name, pixel, color in (("cube", detection.cube, RED), ("box", detection.box, ORANGE)):
        if pixel is not None:
            cv2.circle(canvas, (int(pixel[0]), int(pixel[1])), RADIUS, color, 2)
            _label(canvas, name, np.array(pixel) + [0, -2 * RADIUS], color)
    _label(canvas, status, np.array([8.0, 18.0]), (255, 255, 255))
    return canvas


def _label(canvas: np.ndarray, text: str, position: np.ndarray, color: tuple[int, int, int]) -> None:
    cv2.putText(canvas, text, (int(position[0]), int(position[1])), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1, cv2.LINE_AA)
