# Autonomous ROS 2 Delivery Robot

Autonomous indoor delivery robot built with ROS 2 Jazzy, Gazebo Harmonic, Nav2, LiDAR, mapping, localization, and custom multi-stop mission logic.

## Demo

Validated autonomous route:

```text
home -> room_a -> room_b -> home
```

Successful end-to-end run:

```text
Arrived at room_a
Arrived at room_b
Arrived at home
MULTI-STOP DELIVERY COMPLETE
```

The validated mission completed in approximately 49 seconds, including two 3-second simulated delivery waits.

## Features

- Custom differential-drive robot model
- ROS 2 Jazzy
- Gazebo Harmonic simulation
- Simulated 2D LiDAR
- Wheel odometry and ROS TF tree
- SLAM Toolbox mapping workflow
- AMCL localization workflow
- Nav2 autonomous navigation
- Smac 2D global planner
- Regulated Pure Pursuit controller
- Static global planning with local LiDAR obstacle awareness
- Named delivery destinations
- Custom multi-stop mission node
- Autonomous return-home behavior

## Navigation Architecture

The final deterministic simulation demo uses:

- Gazebo wheel odometry for `odom -> base_footprint`
- Fixed `map -> odom` transform for repeatable simulation localization
- Static navigation map for global planning
- LiDAR-fed local costmap for reactive obstacle handling
- Smac 2D for global path planning
- Regulated Pure Pursuit for path following

A separate SLAM/AMCL workflow was also implemented and tested using SLAM Toolbox and saved occupancy maps.

## Mission Destinations

| Location | X | Y |
|---|---:|---:|
| Home | 0.0 | 0.5 |
| Room A | -1.5 | 0.0 |
| Room B | -1.5 | -1.0 |

## Build

```bash
cd ~/delivery_robot_ws
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install
source install/setup.bash
```

## Run

```bash
./scripts/run_demo.sh
```

Stop the demo with:

```bash
./scripts/stop_demo.sh
```

## Main Packages

- `delivery_robot_description`: robot model, Gazebo world, sensors, maps, and simulation launch files
- `delivery_robot_nav`: Nav2 configuration, named destinations, navigation clients, and delivery mission logic

## Engineering Challenges

The project involved debugging Gazebo/ROS bridging, ARM64 LiDAR rendering, TF consistency, SLAM map artifacts, Nav2 costmaps, lifecycle management, planner/controller tuning, and autonomous multi-goal execution.

## Future Hardware Extension

The software architecture can be transferred to a physical differential-drive platform using encoder-equipped motors, a motor driver, 2D LiDAR, IMU, battery system, and an onboard computer such as a Raspberry Pi 5.
