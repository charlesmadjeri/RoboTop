#!/usr/bin/env python3
"""so101.launch.py - the whole stack, one include per node launch file.

    ros2 launch so101_bringup so101.launch.py                               # simulation
    ros2 launch so101_bringup so101.launch.py use_sim:=false port:=<port>   # real arm
"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, EmitEvent, IncludeLaunchDescription, LogInfo, RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare


def include(package: str, file: str, **arguments) -> IncludeLaunchDescription:
    return IncludeLaunchDescription(
        PathJoinSubstitution([FindPackageShare(package), "launch", file]),
        launch_arguments=arguments.items(),
    )


def stop_on_crash(event, context):
    """A node crashed: stop the stack, so its error stays the last thing on screen."""
    if event.returncode == 0 or context.is_shutdown:
        return None
    message = f"{event.action.name} crashed (exit code {event.returncode}): its error is just above. Stopping the stack."
    return [LogInfo(msg=message), EmitEvent(event=Shutdown(reason=message))]


def generate_launch_description():
    return LaunchDescription([
        RegisterEventHandler(OnProcessExit(on_exit=stop_on_crash)),
        DeclareLaunchArgument("use_sim", default_value="true", description="Simulated backend or real robot"),
        DeclareLaunchArgument("port", default_value="", description="Serial port of the real SO-ARM101"),
        DeclareLaunchArgument("enable_torque", default_value="false",
                              description="Real arm only: true lets the arm follow commands, false leaves it free by hand"),
        DeclareLaunchArgument("camera_index", default_value="0",
                              description="USB camera index of the real arm, -1 disables it"),
        DeclareLaunchArgument("camera_fov_deg", default_value="70.0",
                              description="Horizontal field of view used to estimate the camera intrinsics"),
        DeclareLaunchArgument("camera_width", default_value="640", description="Camera image width"),
        DeclareLaunchArgument("camera_height", default_value="480", description="Camera image height"),
        DeclareLaunchArgument("camera_fourcc", default_value="",
                              description="Camera pixel format, such as MJPG, empty is automatic"),
        DeclareLaunchArgument("camera_pose_file", default_value="",
                              description="Camera pose file of calibrate_camera, empty uses the driver's TF in simulation"),
        include("so101_driver", "driver.launch.py",
                use_sim=LaunchConfiguration("use_sim"), port=LaunchConfiguration("port"),
                enable_torque=LaunchConfiguration("enable_torque"),
                camera_index=LaunchConfiguration("camera_index"),
                camera_fov_deg=LaunchConfiguration("camera_fov_deg"),
                camera_width=LaunchConfiguration("camera_width"),
                camera_height=LaunchConfiguration("camera_height"),
                camera_fourcc=LaunchConfiguration("camera_fourcc")),
        include("so101_description", "viz.launch.py"),
        include("so101_perception", "perception.launch.py", camera_pose_file=LaunchConfiguration("camera_pose_file")),
        include("so101_brain", "brain.launch.py", use_sim=LaunchConfiguration("use_sim")),
    ])
