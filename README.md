# 差速小车仿真：Gazebo + SLAM + Nav2 自主导航

基于 ROS 2 Humble 和 Gazebo Fortress，从零搭建一台两轮差速小车的仿真系统，实现激光建图（SLAM）和自主导航（Nav2）。

## 功能

- 两轮差速小车的 URDF 建模，带碰撞、惯量和激光雷达
- 自定义 Gazebo 世界（带墙体和两个方形障碍物），通过 `ros_gz_bridge` 与 ROS 2 通信
- 使用 `slam_toolbox` 在线建图，保存栅格地图
- 使用 AMCL 定位与 Nav2 完成路径规划、避障和导航

## 环境与依赖

- Ubuntu 22.04
- ROS 2 Humble
- Gazebo Fortress

```bash
sudo apt install ros-humble-desktop ros-humble-ros-gz ros-humble-slam-toolbox \
  ros-humble-navigation2 ros-humble-nav2-bringup ros-humble-teleop-twist-keyboard
```

## 编译

```bash
mkdir -p ~/ros2_ws/src && cd ~/ros2_ws/src
git clone https://github.com/wuhao798/diff-drive-nav2-sim
cd ~/ros2_ws
colcon build --symlink-install
source install/setup.bash
```


## 建图

```bash
ros2 launch my_robot_description slam.launch.py
ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -p speed:=0.2 -p turn:=0.3
ros2 run nav2_map_server map_saver_cli -f ~/maps/my_world
```

## 导航

```bash
ros2 launch my_robot_description nav.launch.py
```

在 RViz 中点击 **Nav2 Goal** 后点击地图某点设定目标点。

## 遇到的问题与解决
rviz中发现，小车转几个弯之后粒子云会发生约15度的偏移，发现是转弯速度过快导致轮子打滑，降低速度后有明显改善，剩余偏差部分通过SLAM补偿

代价地图中出现过幽灵障碍，发现是转速与加速度参数问题，导致导航来回震荡，降低最大转速和加速度后问题解决

## 后续计划

- 加入更多传感器（IMU、摄像头）
- 在动态障碍物环境下测试
- 迁移到 ROS 2 Jazzy + Gazebo Harmonic
