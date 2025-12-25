#!/usr/bin/env python3
"""
ViPlanner Launch File

Launches the ViPlanner node and path follower for navigation.
"""

import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    # Get package directory
    pkg_share = get_package_share_directory('viplanner_ros2')
    
    # Declare launch arguments
    checkpoint_path_arg = DeclareLaunchArgument(
        'checkpoint_path',
        default_value='',
        description='Path to ViPlanner checkpoint file'
    )
    
    mask2former_path_arg = DeclareLaunchArgument(
        'mask2former_path',
        default_value='',
        description='Path to Mask2Former checkpoint file'
    )
    
    device_arg = DeclareLaunchArgument(
        'device',
        default_value='cuda:0',
        description='Device to run inference on'
    )
    
    # Parameter file
    params_file = os.path.join(pkg_share, 'config', 'viplanner_params.yaml')
    
    # ViPlanner node
    viplanner_node = Node(
        package='viplanner_ros2',
        executable='viplanner_node',
        name='viplanner_node',
        output='screen',
        parameters=[
            params_file,
            {
                'checkpoint_path': LaunchConfiguration('checkpoint_path'),
                'mask2former_path': LaunchConfiguration('mask2former_path'),
                'device': LaunchConfiguration('device'),
            }
        ],
        remappings=[
            ('/camera/color/image_raw', '/camera/color/image_raw'),
            ('/camera/depth/image_raw', '/camera/depth/image_raw'),
        ]
    )
    
    # Path follower node
    path_follower_node = Node(
        package='viplanner_ros2',
        executable='path_follower_node',
        name='path_follower_node',
        output='screen',
        parameters=[params_file],
    )
    
    return LaunchDescription([
        checkpoint_path_arg,
        mask2former_path_arg,
        device_arg,
        viplanner_node,
        path_follower_node,
    ])
