#!/bin/bash
# ViPlanner Environment Setup Script
# Based on NavDP baseline installation instructions

set -e

echo "=== ViPlanner Environment Setup ==="

# Check if conda env is active
if [ -z "$CONDA_DEFAULT_ENV" ]; then
    echo "WARNING: No conda environment active. Consider creating one:"
    echo "  conda create -n viplanner python=3.10"
    echo "  conda activate viplanner"
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

echo "Installing PyTorch 2.0.1 with CUDA 11.8..."
pip install torch==2.0.1+cu118 --extra-index-url https://download.pytorch.org/whl/cu118
pip install torchvision==0.15.2+cu118 --extra-index-url https://download.pytorch.org/whl/cu118

echo "Installing mmcv 2.0.0..."
pip install mmcv==2.0.0 -f https://download.openmmlab.com/mmcv/dist/cu118/torch2.0/index.html

echo "Installing mmengine and mmdet..."
pip install mmengine mmdet

echo "Installing panopticapi..."
pip install git+https://github.com/cocodataset/panopticapi.git

echo "Installing ViPlanner..."
cd viplanner
pip install -e .[standard,inference]
cd ..

echo "Installing ROS2 dependencies..."
pip install transforms3d opencv-python scipy

echo ""
echo "=== Setup Complete ==="
echo ""
echo "Checkpoints should be placed in checkpoints/ folder:"
echo "  - model.pt (ViPlanner model)"
echo "  - mask2former checkpoint"
echo ""
echo "To build the ROS2 workspace:"
echo "  cd /path/to/your/ros2_ws"
echo "  ln -s $(pwd)/viplanner_ros2 src/"
echo "  ln -s $(pwd)/simulation src/"
echo "  colcon build --symlink-install"
