from setuptools import setup, find_packages
import os
from glob import glob

package_name = 'viplanner_ros2'

setup(
    name=package_name,
    version='1.0.0',
    packages=find_packages(),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.py')),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Toshith',
    maintainer_email='toshith22@iitk.ac.in',
    description='ROS2 Humble wrapper for ViPlanner visual semantic navigation',
    license='BSD-3-Clause',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'viplanner_node = viplanner_ros2.viplanner_node:main',
            'path_follower_node = viplanner_ros2.path_follower_node:main',
        ],
    },
)
