#!/usr/bin/env python3
"""
Gazebo Simulation Launch File

Launches the warehouse world with TurtleBot3 and required sensors.
"""

import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, SetEnvironmentVariable
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration, Command
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    # Get package directories
    pkg_share = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    pkg_gazebo_ros = get_package_share_directory('gazebo_ros')
    
    # TurtleBot3 model
    turtlebot3_model = os.environ.get('TURTLEBOT3_MODEL', 'waffle')
    
    # World file - no roof warehouse
    world_file = os.path.join(pkg_share, 'worlds', 'no_roof_small_warehouse.world')
    
    # Models path for Gazebo
    models_path = os.path.join(pkg_share, 'models')
    
    # Set GAZEBO_MODEL_PATH
    gazebo_model_path = os.environ.get('GAZEBO_MODEL_PATH', '')
    if gazebo_model_path:
        new_model_path = models_path + ':' + gazebo_model_path
    else:
        new_model_path = models_path
    
    # Launch arguments
    gui_arg = DeclareLaunchArgument(
        'gui',
        default_value='true',
        description='Set to false to run headless'
    )
    
    use_sim_time_arg = DeclareLaunchArgument(
        'use_sim_time',
        default_value='true',
        description='Use simulation time'
    )
    
    x_pose_arg = DeclareLaunchArgument(
        'x_pose',
        default_value='0.0',
        description='Initial x position'
    )
    
    y_pose_arg = DeclareLaunchArgument(
        'y_pose',
        default_value='0.0',
        description='Initial y position'
    )
    
    # Set model path environment variable
    set_gazebo_model_path = SetEnvironmentVariable(
        name='GAZEBO_MODEL_PATH',
        value=new_model_path
    )
    
    # Gazebo server
    gzserver = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_gazebo_ros, 'launch', 'gzserver.launch.py')
        ),
        launch_arguments={'world': world_file}.items()
    )
    
    # Gazebo client
    gzclient = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_gazebo_ros, 'launch', 'gzclient.launch.py')
        ),
        condition=IfCondition(LaunchConfiguration('gui'))
    )
    
    # TurtleBot3 launch (from turtlebot3_gazebo package)
    # If TurtleBot3 packages are installed, include robot spawn
    try:
        pkg_turtlebot3_gazebo = get_package_share_directory('turtlebot3_gazebo')
        spawn_turtlebot = IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(pkg_turtlebot3_gazebo, 'launch', 'spawn_turtlebot3.launch.py')
            ),
            launch_arguments={
                'x_pose': LaunchConfiguration('x_pose'),
                'y_pose': LaunchConfiguration('y_pose'),
            }.items()
        )
        has_turtlebot3 = True
    except:
        has_turtlebot3 = False
        spawn_turtlebot = None
    
    ld = LaunchDescription([
        gui_arg,
        use_sim_time_arg,
        x_pose_arg,
        y_pose_arg,
        set_gazebo_model_path,
        gzserver,
        gzclient,
    ])
    
    if has_turtlebot3 and spawn_turtlebot:
        ld.add_action(spawn_turtlebot)
    
    return ld
