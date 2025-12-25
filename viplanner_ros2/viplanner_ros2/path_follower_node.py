#!/usr/bin/env python3
"""
Path Follower Node - Converts planned path to velocity commands

This node subscribes to the planned path from ViPlanner and publishes
velocity commands to drive the robot along the path.
"""

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy

from geometry_msgs.msg import Twist, PoseStamped
from nav_msgs.msg import Path, Odometry
import tf2_ros
from tf2_ros import TransformException

import numpy as np
import math


class PathFollowerNode(Node):
    """ROS2 Node for following planned paths."""

    def __init__(self):
        super().__init__('path_follower_node')
        
        # Declare parameters
        self.declare_parameter('lookahead_distance', 0.5)  # meters
        self.declare_parameter('max_linear_velocity', 0.5)  # m/s
        self.declare_parameter('max_angular_velocity', 1.0)  # rad/s
        self.declare_parameter('goal_tolerance', 0.2)  # meters
        self.declare_parameter('control_rate', 20.0)  # Hz
        self.declare_parameter('linear_kp', 0.5)  # proportional gain for linear velocity
        self.declare_parameter('angular_kp', 1.5)  # proportional gain for angular velocity
        
        # Get parameters
        self.lookahead_distance = self.get_parameter('lookahead_distance').value
        self.max_linear_velocity = self.get_parameter('max_linear_velocity').value
        self.max_angular_velocity = self.get_parameter('max_angular_velocity').value
        self.goal_tolerance = self.get_parameter('goal_tolerance').value
        self.control_rate = self.get_parameter('control_rate').value
        self.linear_kp = self.get_parameter('linear_kp').value
        self.angular_kp = self.get_parameter('angular_kp').value
        
        # State variables
        self.current_path = None
        self.current_pose = None
        self.path_index = 0
        self.goal_reached = True
        
        # TF buffer and listener
        self.tf_buffer = tf2_ros.Buffer()
        self.tf_listener = tf2_ros.TransformListener(self.tf_buffer, self)
        
        # QoS for sensor data
        sensor_qos = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=1
        )
        
        # Subscribers
        self.path_sub = self.create_subscription(
            Path,
            '/viplanner/planned_path',
            self.path_callback,
            10
        )
        
        self.odom_sub = self.create_subscription(
            Odometry,
            '/odom',
            self.odom_callback,
            sensor_qos
        )
        
        # Publishers
        self.cmd_vel_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.target_pub = self.create_publisher(PoseStamped, '/viplanner/target_pose', 10)
        
        # Control timer
        timer_period = 1.0 / self.control_rate
        self.control_timer = self.create_timer(timer_period, self.control_callback)
        
        self.get_logger().info('Path Follower Node initialized')
        self.get_logger().info(f'  Max linear velocity: {self.max_linear_velocity} m/s')
        self.get_logger().info(f'  Max angular velocity: {self.max_angular_velocity} rad/s')
        self.get_logger().info(f'  Lookahead distance: {self.lookahead_distance} m')

    def path_callback(self, msg: Path):
        """Handle incoming path from ViPlanner."""
        if len(msg.poses) > 0:
            self.current_path = msg
            self.path_index = 0
            self.goal_reached = False
            self.get_logger().info(f'Received path with {len(msg.poses)} waypoints')

    def odom_callback(self, msg: Odometry):
        """Handle incoming odometry."""
        self.current_pose = msg.pose.pose

    def get_yaw_from_quaternion(self, q):
        """Extract yaw from quaternion."""
        siny_cosp = 2.0 * (q.w * q.z + q.x * q.y)
        cosy_cosp = 1.0 - 2.0 * (q.y * q.y + q.z * q.z)
        return math.atan2(siny_cosp, cosy_cosp)

    def get_distance(self, pose1, pose2):
        """Calculate Euclidean distance between two poses."""
        dx = pose2.position.x - pose1.position.x
        dy = pose2.position.y - pose1.position.y
        return math.sqrt(dx * dx + dy * dy)

    def find_lookahead_point(self):
        """Find the lookahead point on the path."""
        if self.current_path is None or self.current_pose is None:
            return None
        
        path_poses = self.current_path.poses
        if len(path_poses) == 0:
            return None
        
        # Find the point on the path that is approximately lookahead_distance ahead
        for i in range(self.path_index, len(path_poses)):
            dist = self.get_distance(self.current_pose, path_poses[i].pose)
            if dist >= self.lookahead_distance:
                self.path_index = i
                return path_poses[i].pose
        
        # If no point found, return the last point
        self.path_index = len(path_poses) - 1
        return path_poses[-1].pose

    def control_callback(self):
        """Main control loop - pure pursuit controller."""
        cmd_vel = Twist()
        
        if self.goal_reached:
            self.cmd_vel_pub.publish(cmd_vel)
            return
        
        if self.current_path is None or self.current_pose is None:
            self.cmd_vel_pub.publish(cmd_vel)
            return
        
        if len(self.current_path.poses) == 0:
            self.cmd_vel_pub.publish(cmd_vel)
            return
        
        # Get final goal
        final_goal = self.current_path.poses[-1].pose
        distance_to_goal = self.get_distance(self.current_pose, final_goal)
        
        # Check if goal reached
        if distance_to_goal < self.goal_tolerance:
            self.goal_reached = True
            self.get_logger().info('Goal reached!')
            self.cmd_vel_pub.publish(cmd_vel)
            return
        
        # Find lookahead point
        target_pose = self.find_lookahead_point()
        if target_pose is None:
            self.cmd_vel_pub.publish(cmd_vel)
            return
        
        # Publish target for visualization
        target_msg = PoseStamped()
        target_msg.header.stamp = self.get_clock().now().to_msg()
        target_msg.header.frame_id = 'odom'
        target_msg.pose = target_pose
        self.target_pub.publish(target_msg)
        
        # Calculate control commands using pure pursuit
        dx = target_pose.position.x - self.current_pose.position.x
        dy = target_pose.position.y - self.current_pose.position.y
        
        # Get current yaw
        current_yaw = self.get_yaw_from_quaternion(self.current_pose.orientation)
        
        # Calculate desired heading
        desired_yaw = math.atan2(dy, dx)
        
        # Calculate heading error
        heading_error = desired_yaw - current_yaw
        
        # Normalize to [-pi, pi]
        while heading_error > math.pi:
            heading_error -= 2.0 * math.pi
        while heading_error < -math.pi:
            heading_error += 2.0 * math.pi
        
        # Calculate distance to target
        target_distance = math.sqrt(dx * dx + dy * dy)
        
        # Pure pursuit control
        # Linear velocity proportional to distance, reduced when turning
        linear_vel = self.linear_kp * target_distance * max(0.3, (1.0 - abs(heading_error) / math.pi))
        
        # Angular velocity proportional to heading error
        angular_vel = self.angular_kp * heading_error
        
        # Apply velocity limits
        cmd_vel.linear.x = np.clip(linear_vel, -self.max_linear_velocity, self.max_linear_velocity)
        cmd_vel.angular.z = np.clip(angular_vel, -self.max_angular_velocity, self.max_angular_velocity)
        
        # If heading error is large, prioritize turning
        if abs(heading_error) > 0.5:  # ~30 degrees
            cmd_vel.linear.x *= 0.3
        
        self.cmd_vel_pub.publish(cmd_vel)


def main(args=None):
    rclpy.init(args=args)
    node = PathFollowerNode()
    
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        # Stop the robot
        stop_cmd = Twist()
        node.cmd_vel_pub.publish(stop_cmd)
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
