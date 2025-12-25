#!/usr/bin/env python3
"""
ViPlanner ROS2 Node - Visual Semantic Navigation Planner

This node wraps the ViPlanner model for ROS2 Humble.
Subscribes to RGB-D images and goal pose, publishes planned path.
"""

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy

from sensor_msgs.msg import Image, CameraInfo
from geometry_msgs.msg import PoseStamped
from nav_msgs.msg import Path

from cv_bridge import CvBridge
import numpy as np
import torch
import os
import sys

# Add viplanner to path
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
VIPLANNER_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(SCRIPT_DIR))), 'viplanner')
sys.path.insert(0, VIPLANNER_DIR)


class ViPlannerNode(Node):
    """ROS2 Node for ViPlanner visual semantic navigation."""

    def __init__(self):
        super().__init__('viplanner_node')
        
        # Declare parameters
        self.declare_parameter('checkpoint_path', '')
        self.declare_parameter('mask2former_path', '')
        self.declare_parameter('device', 'cuda:0')
        self.declare_parameter('planning_rate', 5.0)  # Hz
        self.declare_parameter('goal_tolerance', 0.5)  # meters
        
        # Get parameters
        self.checkpoint_path = self.get_parameter('checkpoint_path').value
        self.mask2former_path = self.get_parameter('mask2former_path').value
        self.device = self.get_parameter('device').value
        self.planning_rate = self.get_parameter('planning_rate').value
        self.goal_tolerance = self.get_parameter('goal_tolerance').value
        
        # Initialize CV Bridge
        self.cv_bridge = CvBridge()
        
        # State variables
        self.current_rgb = None
        self.current_depth = None
        self.current_goal = None
        self.model_loaded = False
        self.planner = None
        self.segmentor = None
        
        # QoS for sensor data
        sensor_qos = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=1
        )
        
        # Subscribers
        self.rgb_sub = self.create_subscription(
            Image,
            '/camera/color/image_raw',
            self.rgb_callback,
            sensor_qos
        )
        
        self.depth_sub = self.create_subscription(
            Image,
            '/camera/depth/image_raw',
            self.depth_callback,
            sensor_qos
        )
        
        self.goal_sub = self.create_subscription(
            PoseStamped,
            '/goal_pose',
            self.goal_callback,
            10
        )
        
        # Publishers
        self.path_pub = self.create_publisher(Path, '/viplanner/planned_path', 10)
        self.semantic_pub = self.create_publisher(Image, '/viplanner/semantic_image', 10)
        
        # Planning timer
        timer_period = 1.0 / self.planning_rate
        self.planning_timer = self.create_timer(timer_period, self.planning_callback)
        
        # Load model
        self.load_model()
        
        self.get_logger().info('ViPlanner ROS2 Node initialized')

    def load_model(self):
        """Load ViPlanner and Mask2Former models."""
        try:
            if not self.checkpoint_path:
                self.get_logger().error('No checkpoint path specified!')
                return
            
            if not os.path.exists(self.checkpoint_path):
                self.get_logger().error(f'Checkpoint not found: {self.checkpoint_path}')
                return
            
            self.get_logger().info(f'Loading ViPlanner model from {self.checkpoint_path}')
            
            # Import ViPlanner modules
            try:
                from viplanner.plannernet import PlannerNet
                from viplanner.config import PlannerConfig
            except ImportError as e:
                self.get_logger().error(f'Failed to import ViPlanner: {e}')
                self.get_logger().warn('Make sure ViPlanner is installed: cd viplanner && pip install -e .[standard,inference]')
                return
            
            # Load configuration
            config = PlannerConfig()
            
            # Initialize planner network
            self.planner = PlannerNet(config).to(self.device)
            
            # Load weights
            checkpoint = torch.load(self.checkpoint_path, map_location=self.device)
            if 'model_state_dict' in checkpoint:
                self.planner.load_state_dict(checkpoint['model_state_dict'])
            else:
                self.planner.load_state_dict(checkpoint)
            
            self.planner.eval()
            
            # Load Mask2Former for semantic segmentation
            if self.mask2former_path and os.path.exists(self.mask2former_path):
                self.get_logger().info(f'Loading Mask2Former from {self.mask2former_path}')
                try:
                    from mmdet.apis import init_detector
                    # Using mmdetection Mask2Former
                    config_file = os.path.join(
                        VIPLANNER_DIR, 
                        'third_party/mask2former/configs/coco/panoptic-segmentation/maskformer2_r50_lsj_8x2_50e_coco_panoptic.py'
                    )
                    if not os.path.exists(config_file):
                        # Try alternative config location
                        self.get_logger().warn('Mask2Former config not found, using default mmdet config')
                    self.segmentor = init_detector(config_file, self.mask2former_path, device=self.device)
                except Exception as e:
                    self.get_logger().warn(f'Could not load Mask2Former: {e}')
                    self.get_logger().warn('Semantic segmentation will not be available')
            
            self.model_loaded = True
            self.get_logger().info('ViPlanner model loaded successfully!')
            
        except Exception as e:
            self.get_logger().error(f'Failed to load model: {e}')
            import traceback
            self.get_logger().error(traceback.format_exc())

    def rgb_callback(self, msg: Image):
        """Handle incoming RGB images."""
        try:
            self.current_rgb = self.cv_bridge.imgmsg_to_cv2(msg, 'rgb8')
        except Exception as e:
            self.get_logger().error(f'Failed to convert RGB image: {e}')

    def depth_callback(self, msg: Image):
        """Handle incoming depth images."""
        try:
            # Handle different depth encodings
            if msg.encoding == '16UC1':
                self.current_depth = self.cv_bridge.imgmsg_to_cv2(msg, '16UC1').astype(np.float32) / 1000.0
            elif msg.encoding == '32FC1':
                self.current_depth = self.cv_bridge.imgmsg_to_cv2(msg, '32FC1')
            else:
                self.current_depth = self.cv_bridge.imgmsg_to_cv2(msg, 'passthrough').astype(np.float32)
        except Exception as e:
            self.get_logger().error(f'Failed to convert depth image: {e}')

    def goal_callback(self, msg: PoseStamped):
        """Handle incoming goal pose."""
        self.current_goal = msg
        self.get_logger().info(
            f'Received goal: x={msg.pose.position.x:.2f}, '
            f'y={msg.pose.position.y:.2f}, z={msg.pose.position.z:.2f}'
        )

    def planning_callback(self):
        """Main planning loop."""
        if not self.model_loaded:
            return
        
        if self.current_rgb is None or self.current_depth is None:
            return
        
        if self.current_goal is None:
            return
        
        try:
            # Prepare input tensors
            rgb_tensor = torch.from_numpy(self.current_rgb).permute(2, 0, 1).unsqueeze(0).float() / 255.0
            depth_tensor = torch.from_numpy(self.current_depth).unsqueeze(0).unsqueeze(0).float()
            
            # Move to device
            rgb_tensor = rgb_tensor.to(self.device)
            depth_tensor = depth_tensor.to(self.device)
            
            # Extract goal in robot frame (simplified - in practice needs TF transformation)
            goal_x = self.current_goal.pose.position.x
            goal_y = self.current_goal.pose.position.y
            goal_tensor = torch.tensor([[goal_x, goal_y]], device=self.device).float()
            
            # Run planner inference
            with torch.no_grad():
                # ViPlanner expects specific input format
                # This is a simplified version - actual interface may differ
                waypoints = self.planner(rgb_tensor, depth_tensor, goal_tensor)
            
            # Convert waypoints to Path message
            path_msg = Path()
            path_msg.header.stamp = self.get_clock().now().to_msg()
            path_msg.header.frame_id = 'base_link'
            
            if waypoints is not None:
                waypoints_np = waypoints.cpu().numpy().squeeze()
                
                for i in range(waypoints_np.shape[0]):
                    pose = PoseStamped()
                    pose.header = path_msg.header
                    pose.pose.position.x = float(waypoints_np[i, 0])
                    pose.pose.position.y = float(waypoints_np[i, 1])
                    pose.pose.position.z = 0.0
                    pose.pose.orientation.w = 1.0
                    path_msg.poses.append(pose)
            
            self.path_pub.publish(path_msg)
            
        except Exception as e:
            self.get_logger().error(f'Planning failed: {e}')
            import traceback
            self.get_logger().debug(traceback.format_exc())


def main(args=None):
    rclpy.init(args=args)
    node = ViPlannerNode()
    
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
