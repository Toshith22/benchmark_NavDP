#!/usr/bin/env python3
"""
ROS2 Launch file for AWS RoboMaker Small Warehouse World.
Launches Gazebo with the warehouse world.
"""

import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch.launch_description_sources import PythonLaunchDescriptionSource
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    # Package directories
    pkg_share = get_package_share_directory('aws_robomaker_small_warehouse_world')
    pkg_gazebo_ros = get_package_share_directory('gazebo_ros')

    # World file
    world_file = os.path.join(pkg_share, 'worlds', 'no_roof_small_warehouse.world')
    
    # Models path for Gazebo
    models_path = os.path.join(pkg_share, 'models')
    
    # Set GAZEBO_MODEL_PATH
    gazebo_model_path = os.environ.get('GAZEBO_MODEL_PATH', '')
    if gazebo_model_path:
        os.environ['GAZEBO_MODEL_PATH'] = models_path + ':' + gazebo_model_path
    else:
        os.environ['GAZEBO_MODEL_PATH'] = models_path

    # Launch arguments
    gui_arg = DeclareLaunchArgument(
        'gui',
        default_value='true',
        description='Set to false to run headless'
    )
    
    paused_arg = DeclareLaunchArgument(
        'paused',
        default_value='false',
        description='Start simulation paused'
    )
    
    use_sim_time_arg = DeclareLaunchArgument(
        'use_sim_time',
        default_value='true',
        description='Use simulation time'
    )

    # Gazebo server launch
    gzserver = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_gazebo_ros, 'launch', 'gzserver.launch.py')
        ),
        launch_arguments={
            'world': world_file,
            'pause': LaunchConfiguration('paused'),
        }.items()
    )

    # Gazebo client launch
    gzclient = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_gazebo_ros, 'launch', 'gzclient.launch.py')
        ),
        condition=IfCondition(LaunchConfiguration('gui'))
    )

    return LaunchDescription([
        gui_arg,
        paused_arg,
        use_sim_time_arg,
        gzserver,
        gzclient,
    ])
