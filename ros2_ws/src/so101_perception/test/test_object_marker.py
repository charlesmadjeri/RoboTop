from builtin_interfaces.msg import Time
from geometry_msgs.msg import PoseStamped
from visualization_msgs.msg import Marker

from so101_perception.object_marker import MARKER_DIAMETER_M, MARKER_NAMESPACE, object_marker


def cube_pose():
    pose = PoseStamped()
    pose.header.stamp = Time(sec=7, nanosec=8)
    pose.header.frame_id = "world"
    pose.pose.position.x, pose.pose.position.y, pose.pose.position.z = 0.1, -0.2, 0.025
    pose.pose.orientation.w = 1.0
    return pose


def test_the_marker_copies_the_cube_pose_stamp_and_frame():
    pose = cube_pose()
    marker = object_marker(pose)
    assert marker.header.frame_id == "world"
    assert marker.header.stamp == pose.header.stamp
    assert marker.pose == pose.pose


def test_the_marker_is_a_sphere_of_fixed_diameter_in_its_own_namespace():
    marker = object_marker(cube_pose())
    assert marker.type == Marker.SPHERE
    assert marker.action == Marker.ADD
    assert marker.ns == MARKER_NAMESPACE
    assert (marker.scale.x, marker.scale.y, marker.scale.z) == (MARKER_DIAMETER_M,) * 3


def test_the_marker_expires_after_one_second_so_a_lost_cube_disappears():
    marker = object_marker(cube_pose())
    assert (marker.lifetime.sec, marker.lifetime.nanosec) == (1, 0)
    assert marker.color.a == 1.0
