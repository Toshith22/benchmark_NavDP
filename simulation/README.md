# AWS RoboMaker Small Warehouse World (ROS2 Humble)

A Gazebo simulation environment for warehouse/logistics robot navigation, based on the [AWS RoboMaker Small Warehouse World](https://github.com/aws-robotics/aws-robomaker-small-warehouse-world) converted to ROS2 Humble.

## Quick Start

```bash
# Build (from rl_sar directory)
source /opt/ros/humble/setup.bash
./build.sh

# Launch with Go2 robot
source install/setup.bash
ros2 launch rl_sar gazebo.launch.py rname:=go2 wname:=warehouse_noroof
```

## Available Worlds

| World              | Description                                           |
| ------------------ | ----------------------------------------------------- |
| `warehouse`        | Full warehouse with roof                              |
| `warehouse_noroof` | Warehouse without roof (recommended - easier to view) |

## Launch Commands

```bash
# No roof version (recommended)
ros2 launch rl_sar gazebo.launch.py rname:=go2 wname:=warehouse_noroof

# Full warehouse with roof
ros2 launch rl_sar gazebo.launch.py rname:=go2 wname:=warehouse
```

## Environment Features

The warehouse world includes:

- Ground/floor with high friction
- Walls enclosing the warehouse
- Multiple shelf types (ShelfD, ShelfE, ShelfF) for navigation obstacles
- Clutter objects (boxes, pallets)
- Buckets and trash cans
- Pallet jack
- Adjustable lighting

## Changes from Upstream

1. **package.xml**: Converted to ROS2 format 3 with ament dependencies
2. **CMakeLists.txt**: Converted to ament_cmake
3. **Launch files**: Converted from XML to Python
4. **Model SDFs**: Fixed URIs from `file://models/` → `model://`

## Directory Structure

```
warehouse_aws/
├── CMakeLists.txt
├── package.xml
├── launch/
│   └── warehouse.launch.py
├── models/           # Gazebo models (shelves, walls, clutter)
├── worlds/
│   ├── small_warehouse.world
│   └── no_roof_small_warehouse.world
├── maps/             # Navigation maps
└── rviz/             # RViz configuration
```

## License

Apache 2.0 (original AWS RoboMaker license)
