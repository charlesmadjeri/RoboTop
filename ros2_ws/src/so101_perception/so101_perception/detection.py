import cv2
import numpy as np

from so101_perception.markers import BOX_ID, CUBE_ID, DICTIONARY

Pixel = tuple[float, float]


def make_detector() -> cv2.aruco.ArucoDetector:
    parameters = cv2.aruco.DetectorParameters()
    parameters.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
    return cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(DICTIONARY), parameters)


DETECTOR = make_detector()


def find_markers(rgb: np.ndarray) -> dict[int, Pixel]:
    corners, ids, _ = DETECTOR.detectMarkers(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY))
    if ids is None:
        return {}
    return {int(i): _center(square) for i, square in zip(ids.ravel(), corners)}


def find_cube(rgb: np.ndarray) -> Pixel | None:
    return find_markers(rgb).get(CUBE_ID)


def find_drop_box(rgb: np.ndarray) -> Pixel | None:
    return find_markers(rgb).get(BOX_ID)


def _center(square: np.ndarray) -> Pixel:
    u, v = square.reshape(4, 2).mean(axis=0)
    return float(u), float(v)
