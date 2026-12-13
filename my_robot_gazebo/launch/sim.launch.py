"""启动 Gazebo Fortress 仿真：世界 + 机器人 + ros_gz_bridge + robot_state_publisher。

相比 v0.1：不再用固定延时(TimerAction)，而是等 Gazebo 的 create 服务就绪后再生成机器人。
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (DeclareLaunchArgument, ExecuteProcess, LogInfo,
                            RegisterEventHandler)
from launch.conditions import IfCondition
from launch.event_handlers import OnProcessExit
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    gz_share = get_package_share_directory('my_robot_gazebo')
    desc_share = get_package_share_directory('my_robot_description')

    urdf_path = os.path.join(desc_share, 'urdf', 'my_robot.urdf')
    default_world = os.path.join(gz_share, 'worlds', 'my_world.sdf')
    rviz_config = os.path.join(gz_share, 'rviz', 'sim.rviz')

    world = LaunchConfiguration('world')
    world_name = LaunchConfiguration('world_name')
    use_rviz = LaunchConfiguration('rviz')

    with open(urdf_path, 'r') as f:
        robot_description = f.read()

    gazebo = ExecuteProcess(
        cmd=['ign', 'gazebo', '-r', '-v', '4', world],
        output='screen',
    )

    # 等待 Gazebo 的 /world/<name>/create 服务出现（最多 120 秒）
    wait_for_world = ExecuteProcess(
        cmd=['timeout', '120', 'bash', '-c',
             ['until ign service -l 2>/dev/null | grep -q "/world/',
              world_name, '/create"; do sleep 0.5; done']],
        output='screen',
    )

    spawn = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=['-world', world_name,
                   '-file', urdf_path,
                   '-name', 'my_robot',
                   '-x', LaunchConfiguration('x'),
                   '-y', LaunchConfiguration('y'),
                   '-z', LaunchConfiguration('z'),
                   '-Y', LaunchConfiguration('yaw')],
        output='screen',
    )

    def spawn_when_ready(event, context):
        if event.returncode != 0:
            return [LogInfo(msg='[my_robot_gazebo] 等待 Gazebo 世界超时(120s)，'
                                '未生成机器人。请检查 Gazebo 是否正常启动、'
                                'world_name 是否与 SDF 中的 world 名一致。')]
        return [LogInfo(msg='[my_robot_gazebo] Gazebo 世界已就绪，生成机器人'), spawn]

    spawn_handler = RegisterEventHandler(
        OnProcessExit(target_action=wait_for_world, on_exit=spawn_when_ready))

    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=[
            '/clock@rosgraph_msgs/msg/Clock[ignition.msgs.Clock',
            '/cmd_vel@geometry_msgs/msg/Twist]ignition.msgs.Twist',
            '/odom@nav_msgs/msg/Odometry[ignition.msgs.Odometry',
            '/scan@sensor_msgs/msg/LaserScan[ignition.msgs.LaserScan',
            '/joint_states@sensor_msgs/msg/JointState[ignition.msgs.Model',
            '/model/my_robot/tf@tf2_msgs/msg/TFMessage[ignition.msgs.Pose_V',
        ],
        remappings=[('/model/my_robot/tf', '/tf')],
        output='screen',
    )

    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{'robot_description': robot_description,
                     'use_sim_time': True}],
        output='screen',
    )

    rviz_args = ['-d', rviz_config] if os.path.exists(rviz_config) else []
    rviz = Node(
        package='rviz2',
        executable='rviz2',
        arguments=rviz_args,
        parameters=[{'use_sim_time': True}],
        condition=IfCondition(use_rviz),
        output='screen',
    )

    return LaunchDescription([
        DeclareLaunchArgument('world', default_value=default_world,
                              description='Path to the SDF world file'),
        DeclareLaunchArgument('world_name', default_value='my_world',
                              description='<world name=...> inside the SDF file'),
        DeclareLaunchArgument('rviz', default_value='true',
                              description='Start RViz with the simulation'),
        DeclareLaunchArgument('x', default_value='0.0'),
        DeclareLaunchArgument('y', default_value='0.0'),
        DeclareLaunchArgument('z', default_value='0.15'),
        DeclareLaunchArgument('yaw', default_value='0.0'),
        gazebo, wait_for_world, spawn_handler,
        bridge, robot_state_publisher, rviz,
    ])
