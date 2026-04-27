"""
Midea M7 Pro — ROS2 Nav2 Bringup Launch Dosyası
Kaynak: /oem/product/config.ini

Bu launch dosyası şunları başlatır:
  1. robot_state_publisher (URDF)
  2. encoder_node (MCU seri port → /odom)
  3. lidar_node (/dev/ttyS1 → /scan)
  4. slam_toolbox VEYA amcl
  5. nav2 (controller + planner + bt navigator)
"""

import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition, UnlessCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():

    # =========================================================
    # Parametreler
    # =========================================================
    use_sim_time = LaunchConfiguration('use_sim_time', default='false')
    slam_mode    = LaunchConfiguration('slam',         default='True')  # True=SLAM, False=AMCL
    map_file     = LaunchConfiguration('map',          default='')

    pkg_bringup = get_package_share_directory('midea_m7_bringup')

    nav2_params_file  = os.path.join(pkg_bringup, 'config', 'nav2_params.yaml')
    urdf_file         = os.path.join(pkg_bringup, 'urdf',   'midea_m7_pro.urdf')
    slam_params_file  = os.path.join(pkg_bringup, 'config', 'slam_toolbox_params.yaml')

    with open(urdf_file, 'r') as f:
        robot_description = f.read()

    # =========================================================
    # 1. Robot State Publisher
    # =========================================================
    robot_state_publisher_node = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        output='screen',
        parameters=[{
            'use_sim_time': use_sim_time,
            'robot_description': robot_description,
        }]
    )

    # =========================================================
    # 2. Encoder Node (MCU seri port)
    # Kaynak: mcu_dev_name=/dev/ttyS2, mcu_baund=115200
    # =========================================================
    encoder_node = Node(
        package='midea_m7_hardware',
        executable='encoder_node',
        name='encoder_node',
        output='screen',
        parameters=[nav2_params_file],
        remappings=[
            ('/odom', '/odom'),
            ('/tf',   '/tf'),
        ]
    )

    # =========================================================
    # 3. Lidar Node
    # Kaynak: lidar_dev_name=/dev/ttyS1, lidar_baund=115200
    # Midea M7 Pro YDLIDAR veya CEAILidar kullanıyor
    # (clean_robotic.strings: CEAILidar, ydlidar_test m7)
    # =========================================================
    lidar_node = Node(
        package='ydlidar_ros2_driver',   # veya ldlidar_stl_ros
        executable='ydlidar_ros2_driver_node',
        name='lidar_node',
        output='screen',
        parameters=[{
            'port':        '/dev/ttyS1',    # lidar_dev_name=/dev/ttyS1
            'baud_rate':   115200,           # lidar_baund=115200
            'frame_id':    'laser',
            'range_min':   0.30,             # lidar_min_dist=300mm → 0.30m
            'range_max':   6.00,             # lidar_max_dist=6000mm → 6.00m
            'frequency':   6.67,             # lidar_period=150ms → ~6.67 Hz
            'angle_min':  -3.14159,
            'angle_max':   3.14159,
        }],
        remappings=[('/scan', '/scan')]
    )

    # =========================================================
    # 4a. SLAM Toolbox (haritalama modu)
    # =========================================================
    slam_toolbox_node = Node(
        condition=IfCondition(slam_mode),
        package='slam_toolbox',
        executable='async_slam_toolbox_node',
        name='slam_toolbox',
        output='screen',
        parameters=[
            slam_params_file,
            {'use_sim_time': use_sim_time}
        ],
    )

    # =========================================================
    # 4b. AMCL (lokalizasyon modu — harita varsa)
    # =========================================================
    amcl_node = Node(
        condition=UnlessCondition(slam_mode),
        package='nav2_amcl',
        executable='amcl',
        name='amcl',
        output='screen',
        parameters=[
            nav2_params_file,
            {'use_sim_time': use_sim_time}
        ],
    )

    # =========================================================
    # 5. Nav2 Stack
    # =========================================================
    nav2_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory('nav2_bringup'),
                'launch', 'navigation_launch.py'
            )
        ),
        launch_arguments={
            'use_sim_time':  use_sim_time,
            'params_file':   nav2_params_file,
        }.items()
    )

    return LaunchDescription([
        DeclareLaunchArgument('use_sim_time', default_value='false',
                              description='Simülasyon zamanı kullan'),
        DeclareLaunchArgument('slam', default_value='True',
                              description='True=SLAM, False=AMCL'),
        DeclareLaunchArgument('map', default_value='',
                              description='AMCL için harita dosyası'),

        robot_state_publisher_node,
        encoder_node,
        lidar_node,
        slam_toolbox_node,
        amcl_node,
        nav2_launch,
    ])
