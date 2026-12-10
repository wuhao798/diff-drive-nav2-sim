import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, TimerAction
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    pkg_share = get_package_share_directory('my_robot_description')
    urdf_path = os.path.join(pkg_share, 'urdf', 'my_robot.urdf')
    world_path = os.path.join(pkg_share, 'worlds', 'my_world.sdf')
    rviz_config = os.path.join(pkg_share, 'rviz', 'sim.rviz')

    use_rviz = LaunchConfiguration('rviz')

    with open(urdf_path, 'r') as f:
        robot_description = f.read()

    gazebo = ExecuteProcess(
        cmd=['ign', 'gazebo', '-r', '-v', '4', world_path],
        output='screen',
    )

    spawn = TimerAction(
        period=5.0,
        actions=[Node(
            package='ros_gz_sim',
            executable='create',
            arguments=['-world', 'my_world', '-file', urdf_path,
                       '-name', 'my_robot', '-z', '0.15'],
            output='screen',
        )],
    )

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
        DeclareLaunchArgument('rviz', default_value='true',
                              description='Start RViz with the simulation'),
        gazebo, spawn, bridge, robot_state_publisher, rviz,
    ])
