from typing import Callable

import numpy as np
from geometry_msgs.msg import PoseStamped
from sensor_msgs.msg import CameraInfo, Image
from visualization_msgs.msg import Marker

from so101_perception.camera_pose_source import ROBOT_FRAME
from so101_perception.hold_policy import DEFAULT_HOLD_FRAMES, HoldPolicy
from so101_perception.detector import detect
from so101_perception.image_message import image_from_rgb, rgb_from_image
from so101_perception.object_marker import OBJECT_MARKER_TOPIC, object_marker
from so101_perception.overlay import draw_overlay, status_line
from so101_perception.pipeline import locate_detection

OBJECT_TOPIC = "/object_position"
DROP_BOX_TOPIC = "/drop_box_position"
OVERLAY_TOPIC = "/perception/annotated_image"
POSE_WARNING_PERIOD_S = 5.0


def pose_message(position: np.ndarray, stamp) -> PoseStamped:
    message = PoseStamped()
    message.header.stamp = stamp
    message.header.frame_id = ROBOT_FRAME
    message.pose.position.x, message.pose.position.y, message.pose.position.z = (float(value) for value in position)
    message.pose.orientation.w = 1.0
    return message


class ObjectPublisher:
    def __init__(
        self,
        node,
        camera_pose: Callable[[], np.ndarray | None],
        cube_height: float,
        box_height: float,
        hold_frames: int = DEFAULT_HOLD_FRAMES,
    ):
        self._node = node
        self._camera_pose = camera_pose
        self._cube_height = cube_height
        self._box_height = box_height
        self._K = None
        self._object_publisher = node.create_publisher(PoseStamped, OBJECT_TOPIC, 10)
        self._drop_box_publisher = node.create_publisher(PoseStamped, DROP_BOX_TOPIC, 10)
        self._overlay_publisher = node.create_publisher(Image, OVERLAY_TOPIC, 1)
        self._marker_publisher = node.create_publisher(Marker, OBJECT_MARKER_TOPIC, 10)
        self._cube_hold = HoldPolicy[PoseStamped](hold_frames)
        self._box_hold = HoldPolicy[PoseStamped](hold_frames)

    def on_camera_info(self, info: CameraInfo) -> None:
        self._K = np.array(info.k).reshape(3, 3)

    def on_image(self, image: Image) -> None:
        if self._K is None:
            return
        rgb = rgb_from_image(image)
        observe = getattr(self._camera_pose, "observe", None)
        if observe is not None:
            observe(rgb, self._K)
        found = detect(rgb)
        self._publish_overlay(image, rgb, found)
        pose = self._camera_pose()
        if pose is None:
            self._node.get_logger().warning(
                "camera pose unknown: nothing published", throttle_duration_sec=POSE_WARNING_PERIOD_S
            )
            return
        cube, box = locate_detection(found, self._K, pose, self._cube_height, self._box_height)
        cube_pose = self._publish(self._cube_hold, self._object_publisher, cube, image.header.stamp)
        if cube_pose is not None:
            self._marker_publisher.publish(object_marker(cube_pose))
        self._publish(self._box_hold, self._drop_box_publisher, box, image.header.stamp)

    def _publish_overlay(self, image: Image, rgb, found) -> None:
        tags = getattr(self._camera_pose, "tags", {})
        status = status_line(self._camera_pose() is not None, getattr(self._camera_pose, "side_error", None))
        self._overlay_publisher.publish(image_from_rgb(draw_overlay(rgb, found, tags, status), image.header))

    @staticmethod
    def _publish(policy: HoldPolicy[PoseStamped], publisher, position: np.ndarray | None, stamp) -> PoseStamped | None:
        reading = policy.update(None if position is None else pose_message(position, stamp))
        if reading.value is not None:
            publisher.publish(reading.value)
        return reading.value
