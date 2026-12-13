# 差速小车仿真：Gazebo + SLAM + Nav2 自主导航

基于 ROS 2 Humble 和 Gazebo Fortress，从零搭建一台两轮差速小车的仿真系统，实现激光建图（SLAM）和自主导航（Nav2）。下一步目标是在更复杂的地图中做自动巡检，见 [路线图](docs/ROADMAP.md)。


## 功能

- 两轮差速小车的 URDF 建模，带碰撞、惯量和激光雷达
- 自定义 Gazebo 世界（带墙体和两个方形障碍物），通过 `ros_gz_bridge` 与 ROS 2 通信
- 使用 `slam_toolbox` 在线建图，保存栅格地图
- 使用 AMCL 定位与 Nav2 完成路径规划、避障和导航
- launch 文件基于“就绪检测”而不是固定延时启动，世界、地图、参数文件都可以通过参数替换

## 仓库结构

| 包 | 内容 |
| --- | --- |
| `my_robot_description` | 机器人 URDF 模型、模型查看 launch |
| `my_robot_gazebo` | Gazebo 世界、仿真 launch（世界 + 机器人 + 桥接 + RViz） |
| `my_robot_nav` | slam_toolbox / Nav2 参数、地图、建图与导航 launch |

依赖关系：`my_robot_nav` → `my_robot_gazebo` → `my_robot_description`。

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
mkdir -p ~/my_robot_ws/src && cd ~/my_robot_ws/src
git clone https://github.com/wuhao798/diff-drive-nav2-sim my_robot
cd ~/my_robot_ws
colcon build --symlink-install
source install/setup.bash
```

## 使用

### 只看仿真

```bash
ros2 launch my_robot_gazebo sim.launch.py
# 可选参数：world, world_name, rviz, x, y, z, yaw
```

### 建图

```bash
ros2 launch my_robot_nav slam.launch.py
ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -p speed:=0.2 -p turn:=0.3
ros2 run nav2_map_server map_saver_cli -f ~/maps/my_world
```

### 导航

```bash
ros2 launch my_robot_nav nav.launch.py
```

在 RViz 中点击 **Nav2 Goal** 后点击地图某点设定目标点。

换成自己的世界和地图：

```bash
ros2 launch my_robot_nav nav.launch.py \
  world:=/path/to/world.sdf world_name:=my_world map:=/path/to/map.yaml
```

### 查看机器人模型

```bash
ros2 launch my_robot_description display.launch.py
```

## 遇到的问题与解决

rviz中发现，小车转几个弯之后粒子云会发生约15度的偏移，发现是转弯速度过快导致轮子打滑，降低速度后有明显改善，剩余偏差部分通过SLAM补偿

代价地图中出现过幽灵障碍，发现是转速与加速度参数问题，导致导航来回震荡，降低最大转速和加速度后问题解决

## 版本说明

- **v0.2**：拆分为三个包；launch 改为就绪检测启动；增加 world / map / 初始位姿等 launch 参数。**包名与 launch 命令有变化**（`my_robot_description` 的 `sim/slam/nav` launch 分别迁移到 `my_robot_gazebo` 和 `my_robot_nav`）。
- **v0.1**：单包版本，Gazebo + SLAM + Nav2 基线。

## 后续计划

见 [docs/ROADMAP.md](docs/ROADMAP.md)。

## License

Apache-2.0
