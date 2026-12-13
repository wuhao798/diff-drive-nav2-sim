"""仿真 + Nav2（AMCL 定位 + 已有地图导航）。

等到 /scan 有数据后再启动 Nav2 和 RViz，取代 v0.1 中固定 8/10 秒的延时。
地图、参数文件、世界均可通过 launch 参数替换，方便换场景：

  ros2 launch my_robot_nav nav.launch.py map:=/path/to/map.yaml \
      world:=/path/to/world.sdf world_name:=my_world
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (DeclareLaunchArgument, ExecuteProcess,
                            IncludeLaunchDescription, LogInfo,
                            RegisterEventHandler)
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    nav_share = get_package_share_directory('my_robot_nav')
    gz_share = get_package_share_directory('my_robot_gazebo')
    nav2 = get_package_share_directory('nav2_bringup')

    # 仿真（不开它自带的 RViz，用 Nav2 自己的）
    sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(gz_share, 'launch', 'sim.launch.py')),
        launch_arguments={
            'rviz': 'false',
            'world': LaunchConfiguration('world'),
            'world_name': LaunchConfiguration('world_name'),
        }.items(),
    )

    wait_for_scan = ExecuteProcess(
        cmd=['timeout', '180', 'bash', '-c',
             'ros2 topic echo --once /scan --no-arr > /dev/null'],
        output='screen',
    )

    navigation = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(nav2, 'launch', 'bringup_launch.py')),
        launch_arguments={
            'map': LaunchConfiguration('map'),
            'params_file': LaunchConfiguration('params_file'),
            'use_sim_time': 'true',
        }.items(),
    )

    rviz = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(nav2, 'launch', 'rviz_launch.py')))

    def start_nav_when_ready(event, context):
        if event.returncode != 0:
            return [LogInfo(msg='[my_robot_nav] 等待 /scan 超时(180s)，未启动 Nav2。')]
        return [LogInfo(msg='[my_robot_nav] /scan 已就绪，启动 Nav2'),
                navigation, rviz]

    return LaunchDescription([
        DeclareLaunchArgument(
            'world',
            default_value=os.path.join(gz_share, 'worlds', 'my_world.sdf')),
        DeclareLaunchArgument('world_name', default_value='my_world'),
        DeclareLaunchArgument(
            'map',
            default_value=os.path.join(nav_share, 'maps', 'my_world.yaml')),
        DeclareLaunchArgument(
            'params_file',
            default_value=os.path.join(nav_share, 'config', 'nav2_params.yaml')),
        sim,
        wait_for_scan,
        RegisterEventHandler(
            OnProcessExit(target_action=wait_for_scan,
                          on_exit=start_nav_when_ready)),
    ])
