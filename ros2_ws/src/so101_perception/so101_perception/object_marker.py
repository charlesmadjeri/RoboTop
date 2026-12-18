from builtin_interfaces.msg import Duration
from geometry_msgs.msg import PoseStamped
from visualization_msgs.msg import Marker

OBJECT_MARKER_TOPIC = "/perception/object_marker"
MARKER_NAMESPACE = "perceived_object"
MARKER_DIAMETER_M = 0.03
MARKER_LIFETIME_S = 1
MARKER_RGB = (1.0, 0.78, 0.0)


def object_marker(pose: PoseStamped) -> Marker:
    marker = Marker()
    marker.header.stamp = pose.header.stamp
    marker.header.frame_id = pose.header.frame_id
    marker.ns = MARKER_NAMESPACE
    marker.id = 0
    marker.type = Marker.SPHERE
    marker.action = Marker.ADD
    marker.pose = pose.pose
    marker.scale.x = marker.scale.y = marker.scale.z = MARKER_DIAMETER_M
    marker.color.r, marker.color.g, marker.color.b = MARKER_RGB
    marker.color.a = 1.0
    marker.lifetime = Duration(sec=MARKER_LIFETIME_S)
    return marker
