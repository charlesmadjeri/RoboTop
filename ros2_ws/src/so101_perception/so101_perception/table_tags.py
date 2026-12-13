import cv2
import numpy as np

from so101_perception.markers import DICTIONARY, TABLE_IDS, TAG_SIDE_M
from so101_perception.projection import project_to_plane
from so101_perception.tag_layout import TAG_PLANE_Z, reference_in_robot, tag_corners

def make_detector() -> cv2.aruco.ArucoDetector:
    parameters = cv2.aruco.DetectorParameters()
    parameters.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
    return cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(DICTIONARY), parameters)


DETECTOR = make_detector()


def detect_tags(rgb: np.ndarray) -> dict[int, np.ndarray]:
    corners, ids, _ = DETECTOR.detectMarkers(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY))
    if ids is None:
        return {}
    return {int(i): square.reshape(4, 2) for i, square in zip(ids.ravel(), corners)}


def camera_pose_from_reference(corners: np.ndarray, K: np.ndarray) -> np.ndarray | None:
    found, rotation_vector, translation = cv2.solvePnP(
        tag_corners(), corners.astype(np.float64), K, None, flags=cv2.SOLVEPNP_IPPE_SQUARE
    )
    if not found:
        return None
    camera_from_tag = np.eye(4)
    camera_from_tag[:3, :3] = cv2.Rodrigues(rotation_vector)[0]
    camera_from_tag[:3, 3] = translation.ravel()
    return reference_in_robot() @ np.linalg.inv(camera_from_tag)


def side_error(tags: dict[int, np.ndarray], K: np.ndarray, robot_from_camera: np.ndarray) -> float | None:
    errors = []
    for marker_id in TABLE_IDS:
        if marker_id in tags:
            errors.append(_side_error_of(tags[marker_id], K, robot_from_camera))
    return None if not errors else float(np.mean(errors))


def _side_error_of(corners: np.ndarray, K: np.ndarray, robot_from_camera: np.ndarray) -> float:
    on_table = np.array([project_to_plane(u, v, K, robot_from_camera, TAG_PLANE_Z)[:2] for u, v in corners])
    sides = np.linalg.norm(np.roll(on_table, -1, axis=0) - on_table, axis=1)
    return float(np.abs(sides - TAG_SIDE_M).mean())
