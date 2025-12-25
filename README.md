# ViPlanner ROS2 Benchmark

ROS2 Humble wrapper for [ViPlanner](https://github.com/leggedrobotics/viplanner) visual semantic navigation, set up following the [NavDP baseline instructions](https://github.com/InternRobotics/NavDP).

## 📁 Structure

```
benchmark_NavDP/
├── viplanner/              # Original ViPlanner repository
├── checkpoints/            # Model weights
│   ├── model.pt            # ViPlanner checkpoint
│   └── mask2former_*.pth   # Mask2Former checkpoint
├── viplanner_ros2/         # ROS2 wrapper package
└── simulation/             # Gazebo simulation (AWS warehouse)
```

## 🛠️ Installation

### 1. Environment Setup

```bash
# Create and activate conda environment
conda create -n viplanner python=3.10
conda activate viplanner

# Run setup script
chmod +x setup_env.sh
./setup_env.sh
```

### 2. Checkpoints

Place checkpoints in `checkpoints/` folder:

- **ViPlanner**: [Download](https://drive.google.com/file/d/1PY7XBkyIGESjdh1cMSiJgwwaIT0WaxIc/view?usp=sharing) → `model.pt`
- **Mask2Former**: [Download](https://drive.google.com/file/d/1DZoaLbXA1qPtg-gUKRUWS2rOH2tvDOOl/view?usp=sharing)

### 3. ROS2 Workspace Setup

```bash
# Source ROS2 Humble
source /opt/ros/humble/setup.bash

# Create workspace and symlink packages
mkdir -p ~/viplanner_ws/src
cd ~/viplanner_ws/src
ln -s /path/to/benchmark_NavDP/viplanner_ros2 .
ln -s /path/to/benchmark_NavDP/simulation viplanner_simulation

# Build
cd ~/viplanner_ws
colcon build --symlink-install
source install/setup.bash
```

### 4. TurtleBot3 Setup

```bash
# Install TurtleBot3 packages
sudo apt install ros-humble-turtlebot3-gazebo ros-humble-turtlebot3-description

# Set TurtleBot3 model
export TURTLEBOT3_MODEL=waffle
```

## 🚀 Usage

### Launch Full Navigation

```bash
# Terminal 1: Launch everything
source ~/viplanner_ws/install/setup.bash
export TURTLEBOT3_MODEL=waffle
ros2 launch viplanner_simulation full_navigation.launch.py
```

### Manual Launch (Step-by-Step)

```bash
# Terminal 1: Gazebo simulation
ros2 launch viplanner_simulation gazebo_sim.launch.py

# Terminal 2: ViPlanner nodes
ros2 launch viplanner_ros2 viplanner.launch.py \
    checkpoint_path:=/path/to/checkpoints/model.pt \
    mask2former_path:=/path/to/checkpoints/mask2former_*.pth

# Terminal 3: RViz
rviz2 -d simulation/rviz/viplanner.rviz
```

### Set Navigation Goal

In RViz2, use the **2D Goal Pose** tool to set a navigation goal. The robot will:

1. ViPlanner generates a path from RGB-D images
2. Path follower converts path to velocity commands
3. Robot navigates to the goal

## 📡 ROS2 Topics

| Topic                     | Type                        | Direction | Description        |
| ------------------------- | --------------------------- | --------- | ------------------ |
| `/camera/color/image_raw` | `sensor_msgs/Image`         | Subscribe | RGB camera input   |
| `/camera/depth/image_raw` | `sensor_msgs/Image`         | Subscribe | Depth camera input |
| `/goal_pose`              | `geometry_msgs/PoseStamped` | Subscribe | Navigation goal    |
| `/odom`                   | `nav_msgs/Odometry`         | Subscribe | Robot odometry     |
| `/viplanner/planned_path` | `nav_msgs/Path`             | Publish   | Planned trajectory |
| `/cmd_vel`                | `geometry_msgs/Twist`       | Publish   | Velocity commands  |

## 📋 Requirements

- ROS2 Humble
- Python 3.10
- PyTorch 2.0.1 + CUDA 11.8
- mmcv 2.0.0, mmdet, mmengine
- TurtleBot3 packages

## 🔧 Parameters

See `viplanner_ros2/config/viplanner_params.yaml` for configurable parameters:

- `planning_rate`: Path planning frequency (Hz)
- `max_linear_velocity`: Maximum forward speed (m/s)
- `max_angular_velocity`: Maximum turning speed (rad/s)
- `lookahead_distance`: Pure pursuit lookahead (m)

## 📚 References

- [ViPlanner Paper](https://arxiv.org/abs/2310.00982)
- [ViPlanner GitHub](https://github.com/leggedrobotics/viplanner)
- [NavDP Benchmark](https://github.com/InternRobotics/NavDP)
