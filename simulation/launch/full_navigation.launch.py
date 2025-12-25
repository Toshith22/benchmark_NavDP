#!/usr/bin/env python3
"""
Complete Navigation Launch File

Launches everything needed for ViPlanner navigation:
- Gazebo warehouse simulation with TurtleBot3
- ViPlanner and path follower nodes
- RViz2 visualization
"""

import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    # Get package directories
    pkg_viplanner = get_package_share_directory('viplanner_ros2')
    
    # Try to get simulation package
    try:
        pkg_simulation = get_package_share_directory('viplanner_simulation')
    except:
        # Use local path
        pkg_simulation = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    # Default checkpoint paths (user should override)
    base_path = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    default_checkpoint = os.path.join(base_path, 'checkpoints', 'model.pt')
    default_mask2former = os.path.join(base_path, 'checkpoints', 
        'mask2former_r50_8xb2-lsj-50e_coco-panoptic_20230118_125535-54df384a.pth')
    
    # Launch arguments
    gui_arg = DeclareLaunchArgument(
        'gui',
        default_value='true',
        description='Launch Gazebo GUI'
    )
    
    rviz_arg = DeclareLaunchArgument(
        'rviz',
        default_value='true',
        description='Launch RViz2'
    )
    
    checkpoint_arg = DeclareLaunchArgument(
        'checkpoint_path',
        default_value=default_checkpoint,
        description='Path to ViPlanner checkpoint'
    )
    
    mask2former_arg = DeclareLaunchArgument(
        'mask2former_path',
        default_value=default_mask2former,
        description='Path to Mask2Former checkpoint'
    )
    
    # Gazebo simulation
    gazebo_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_simulation, 'launch', 'gazebo_sim.launch.py')
        ),
        launch_arguments={
            'gui': LaunchConfiguration('gui'),
        }.items()
    )
    
    # ViPlanner nodes (delayed start to allow Gazebo to initialize)
    viplanner_launch = TimerAction(
        period=5.0,  # Wait 5 seconds for Gazebo
        actions=[
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(
                    os.path.join(pkg_viplanner, 'launch', 'viplanner.launch.py')
                ),
                launch_arguments={
                    'checkpoint_path': LaunchConfiguration('checkpoint_path'),
                    'mask2former_path': LaunchConfiguration('mask2former_path'),
                }.items()
            )
        ]
    )
    
    # RViz2
    rviz_config = os.path.join(pkg_simulation, 'rviz', 'viplanner.rviz')
    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        arguments=['-d', rviz_config] if os.path.exists(rviz_config) else [],
        condition=IfCondition(LaunchConfiguration('rviz')),
        output='screen'
    )
    
    return LaunchDescription([
        gui_arg,
        rviz_arg,
        checkpoint_arg,
        mask2former_arg,
        gazebo_launch,
        viplanner_launch,
        rviz_node,
    ])
