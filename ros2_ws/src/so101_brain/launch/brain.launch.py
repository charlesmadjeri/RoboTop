#!/usr/bin/env python3
"""brain.launch.py — launches the brain of the arm (IK + pick & place)."""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, PythonExpression
from launch_ros.actions import Node


def generate_launch_description():
    on_real_arm = PythonExpression(["'", LaunchConfiguration("use_sim"), "'.lower() == 'false'"])
    return LaunchDescription([
        DeclareLaunchArgument("use_sim", default_value="true", description="Simulated backend or real robot"),
        Node(
            package="so101_brain",
            executable="brain",
            name="so101_brain",
            output="screen",
            parameters=[{"require_temperature": on_real_arm}],
        ),
        Node(package="so101_brain", executable="rviz_buttons", name="rviz_buttons", output="screen"),
    ])
