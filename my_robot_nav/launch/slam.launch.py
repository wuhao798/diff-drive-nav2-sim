"""仿真 + slam_toolbox 在线建图。

等到 /scan 有数据（说明机器人已生成、桥接正常）后再启动 slam_toolbox，
取代 v0.1 中固定 8 秒的延时。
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
    slam_toolbox = get_package_share_directory('slam_toolbox')

    sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(gz_share, 'launch', 'sim.launch.py')),
        launch_arguments={
            'world': LaunchConfiguration('world'),
            'world_name': LaunchConfiguration('world_name'),
        }.items(),
    )

    wait_for_scan = ExecuteProcess(
        cmd=['timeout', '180', 'bash', '-c',
             'ros2 topic echo --once /scan --no-arr > /dev/null'],
        output='screen',
    )

    slam = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(slam_toolbox, 'launch', 'online_async_launch.py')),
        launch_arguments={
            'slam_params_file': LaunchConfiguration('slam_params_file'),
            'use_sim_time': 'true',
        }.items(),
    )

    def start_slam_when_ready(event, context):
        if event.returncode != 0:
            return [LogInfo(msg='[my_robot_nav] 等待 /scan 超时(180s)，未启动 slam_toolbox。')]
        return [LogInfo(msg='[my_robot_nav] /scan 已就绪，启动 slam_toolbox'), slam]

    return LaunchDescription([
        DeclareLaunchArgument(
            'world',
            default_value=os.path.join(gz_share, 'worlds', 'my_world.sdf')),
        DeclareLaunchArgument('world_name', default_value='my_world'),
        DeclareLaunchArgument(
            'slam_params_file',
            default_value=os.path.join(nav_share, 'config', 'slam.yaml')),
        sim,
        wait_for_scan,
        RegisterEventHandler(
            OnProcessExit(target_action=wait_for_scan,
                          on_exit=start_slam_when_ready)),
    ])
