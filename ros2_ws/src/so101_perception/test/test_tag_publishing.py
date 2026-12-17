import numpy as np
from scene_images import K, ROBOT_FROM_CAMERA
from sensor_msgs.msg import CameraInfo
from test_object_publisher import FakeNode, image_of

from so101_perception.camera_pose_source import make_camera_pose_source
from so101_perception.image_message import rgb_from_image
from so101_perception.pose_file import save_pose
from so101_perception.object_publisher import DROP_BOX_TOPIC, OBJECT_TOPIC, OVERLAY_TOPIC, ObjectPublisher
from so101_perception.projection import CUBE_CENTER_HEIGHT, DROP_BOX_BLOB_HEIGHT
from so101_perception.tag_camera_pose import TagCameraPose


class FakeTagPose:
    def __init__(self, pose):
        self.pose = pose
        self.tags = {}
        self.side_error = None
        self.seen = []

    def observe(self, rgb, K):
        self.seen.append((rgb.shape, K.copy()))

    def __call__(self):
        return self.pose


def start(pose_source):
    node = FakeNode()
    publisher = ObjectPublisher(node, pose_source, CUBE_CENTER_HEIGHT, DROP_BOX_BLOB_HEIGHT)
    publisher.on_camera_info(CameraInfo(k=K.flatten().tolist()))
    return node, publisher


def test_the_pose_source_sees_each_image_before_the_targets_are_located():
    source = FakeTagPose(ROBOT_FROM_CAMERA)
    node, publisher = start(source)
    publisher.on_image(image_of("both"))
    assert len(source.seen) == 1 and source.seen[0][0] == (240, 320, 3)
    assert len(node.publishers[OBJECT_TOPIC].messages) == len(node.publishers[DROP_BOX_TOPIC].messages) == 1


def test_a_pose_source_that_has_no_pose_yet_publishes_no_position_but_still_the_overlay():
    node, publisher = start(FakeTagPose(None))
    publisher.on_image(image_of("both"))
    assert node.publishers[OBJECT_TOPIC].messages == []
    assert len(node.publishers[OVERLAY_TOPIC].messages) == 1
    assert len(node.logger.warnings) == 1


def test_the_annotated_image_keeps_the_stamp_and_the_size_of_the_camera_image():
    node, publisher = start(lambda: ROBOT_FROM_CAMERA)
    source = image_of("both")
    publisher.on_image(source)
    [annotated] = node.publishers[OVERLAY_TOPIC].messages
    assert annotated.header.stamp == source.header.stamp
    assert (annotated.height, annotated.width, annotated.encoding) == (source.height, source.width, "rgb8")
    assert not np.array_equal(rgb_from_image(annotated), rgb_from_image(source))


def test_the_tag_pose_source_is_chosen_when_asked_and_a_file_still_wins(tmp_path):
    assert isinstance(make_camera_pose_source(None, "", True), TagCameraPose)
    pose_file = tmp_path / "pose.json"
    save_pose(pose_file, np.eye(4))
    assert not isinstance(make_camera_pose_source(None, str(pose_file), True), TagCameraPose)


def test_an_image_before_the_camera_info_is_skipped_without_a_pose_warning():
    node = FakeNode()
    publisher = ObjectPublisher(node, FakeTagPose(None), CUBE_CENTER_HEIGHT, DROP_BOX_BLOB_HEIGHT)
    publisher.on_image(image_of("both"))
    assert node.logger.warnings == [] and node.publishers[OVERLAY_TOPIC].messages == []
