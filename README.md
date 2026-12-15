# Autonomous ROS 2 Delivery Robot

A simulated indoor delivery robot built with **ROS 2 Jazzy, Gazebo Harmonic, Nav2, 2D LiDAR, SLAM Toolbox, and custom Python mission logic**. The robot autonomously navigates a multi-stop delivery route, waits at destinations, and returns home.

[![Autonomous delivery demo](demo%20success.jpg)](demo.mp4)

**[▶ Watch the autonomous delivery demo](demo.mp4)**

## Project Highlights

- Built a custom differential-drive robot model and indoor Gazebo environment
- Integrated wheel odometry, TF, simulated 2D LiDAR, and ROS-Gazebo bridges
- Implemented sequential `NavigateToPose` action goals in Python
- Configured Nav2 with **Smac 2D** global planning and **Regulated Pure Pursuit** control
- Used a static global costmap with LiDAR-aware local obstacle handling
- Implemented and tested a separate **SLAM Toolbox + AMCL** mapping/localization workflow
- Added a one-command clean-start demo that launches the full stack and verifies the mission
- Validated autonomous `room_a → room_b → home` delivery from a clean start

## Demo Mission

```text
home → room_a → room_b → home
```

| Location | X (m) | Y (m) | Yaw (rad) |
|---|---:|---:|---:|
| Home | 0.0 | 0.5 | 0.0 |
| Room A | -1.5 | 0.0 | 0.0 |
| Room B | -1.5 | -1.0 | 0.0 |

A successful run produces:

```text
Arrived at room_a
Arrived at room_b
Arrived at home
MULTI-STOP DELIVERY COMPLETE
DELIVERY DEMO SUCCESSFUL
```

The tested mission typically completes in roughly **50–55 seconds**, including two 3-second simulated delivery waits.

## System Architecture

```mermaid
flowchart LR
    Mission[Multi-stop mission node] -->|NavigateToPose action| BT[Nav2 BT Navigator]
    BT --> Planner[Smac 2D Planner]
    BT --> Controller[Regulated Pure Pursuit]

    Map[Static navigation map] --> Global[Global costmap]
    Global --> Planner

    Lidar[2D LiDAR] --> Local[Local costmap]
    Local --> Controller

    Controller -->|cmd_vel| Robot[Gazebo differential-drive robot]
    Robot -->|odom + TF| BT
    Robot --> Lidar
```

### Navigation architecture

The final deterministic simulation demo uses:

- Gazebo wheel odometry for `odom → base_footprint`
- A fixed `map → odom` transform for repeatable simulation localization
- A static occupancy map + inflation for global planning
- LiDAR-fed local costmap data for reactive obstacle awareness
- Smac 2D for global path planning
- Regulated Pure Pursuit for path following

A separate mapping/localization workflow was also implemented and tested with **SLAM Toolbox** and **AMCL**. The deterministic mode is used for the portfolio demo so repeated runs begin from a known, reproducible navigation state.

## Mission Logic

The custom Python mission node uses the Nav2 `NavigateToPose` action interface and executes goals sequentially:

```text
load named destinations
        ↓
send room_a goal
        ↓
wait for Nav2 result
        ↓
3 second delivery wait
        ↓
send room_b goal
        ↓
wait + delivery delay
        ↓
return home
```

The next destination is sent only after the current Nav2 action finishes successfully.

## Robot and Sensors

The simulated platform contains:

- `0.45 m × 0.32 m` chassis
- Two driven wheels + caster
- `0.08 m` wheel radius
- `0.36 m` wheel separation
- Differential-drive Gazebo plugin
- Wheel odometry
- 2D LiDAR
- Conservative Nav2 robot radius of approximately `0.28 m`

## Repository Structure

```text
ros2-autonomous-delivery-robot/
├── README.md
├── demo.mp4
├── demo success.jpg
├── scripts/
│   ├── run_demo.sh
│   └── stop_demo.sh
└── src/
    ├── delivery_robot_description/
    │   ├── config/
    │   ├── launch/
    │   ├── maps/
    │   ├── urdf/
    │   └── worlds/
    └── delivery_robot_nav/
        ├── config/
        └── delivery_robot_nav/
            ├── delivery_navigator.py
            ├── delivery_mission.py
            └── multi_stop_delivery.py
```

## Key ROS 2 Interfaces

The system uses ROS 2 topics, TF, and actions including:

- `/cmd_vel` — velocity commands
- `/odom` — wheel odometry
- `/scan` — 2D LiDAR measurements
- `/tf` — coordinate transforms
- `/clock` — Gazebo simulation time
- `NavigateToPose` — Nav2 action used by the custom mission node

Core TF chain:

```text
map → odom → base_footprint → base_link → lidar_link
```

## Quick Start

Tested with **Ubuntu 24.04 ARM64**, **ROS 2 Jazzy**, and **Gazebo Harmonic**.

Build the workspace:

```bash
git clone https://github.com/AbiR314159/ros2-autonomous-delivery-robot.git
cd ros2-autonomous-delivery-robot
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install
source install/setup.bash
```

Run the complete autonomous demo:

```bash
./scripts/run_demo.sh
```

The script performs a clean startup, launches Gazebo and the navigation stack, verifies required topics/TF/Nav2 readiness, moves the robot to its start position, and runs the complete delivery mission.

If Nav2 rejects, aborts, or cancels a mission goal, the mission stops at that
destination and the demo exits with an error. Check
`/tmp/delivery_robot_mission.log` for the failed destination and
`/tmp/delivery_robot_nav.log` for Nav2 diagnostics.

Stop all demo processes:

```bash
./scripts/stop_demo.sh
```

## Mapping Workflow

The project includes both mapping experiments and a deterministic navigation map:

- Raw SLAM occupancy map
- Cleaned SLAM map
- Saved map configuration
- Deterministic map matching the Gazebo environment for repeatable navigation testing

This separation made it possible to debug mapping artifacts independently from planner/controller behavior.

## Key Engineering Decisions

**Static global planning + local LiDAR awareness.** Early testing showed that noisy live obstacle observations could destabilize global planning in the deterministic simulation. The final global costmap therefore uses the known static map and inflation, while the local costmap retains LiDAR obstacle awareness for reactive control.

**Deterministic final localization.** The final portfolio demo uses Gazebo odometry with a fixed `map → odom` transform. SLAM and AMCL were implemented and tested separately, but deterministic localization makes the one-command demo reproducible and keeps mapping noise from being confused with navigation performance.

**Action-based mission control.** Navigation uses ROS 2 actions rather than services because navigation is long-running, provides feedback, can fail or be cancelled, and must report completion before the mission advances to the next stop.

## Engineering Challenges

Development required debugging several distributed robotics issues, including:

- TF trees that became disconnected between `map`, `odom`, and `base_link`
- SLAM occupancy-map artifacts and inflated obstacle speckles
- Nav2 lifecycle activation and startup ordering
- Planner failures caused by costmap configuration
- LiDAR rendering and update-rate constraints on ARM64
- Global vs. local obstacle-layer behavior
- Simulation-time consistency
- Stale ROS/Gazebo processes during clean restarts
- Resource constraints in a 4 GB virtual machine

The final `run_demo.sh` was validated from a clean state with exit code `0` and a complete multi-stop autonomous mission.

## Future Hardware Extension

The same software architecture can be transferred to a physical differential-drive robot using encoder-equipped motors, a motor driver, 2D LiDAR, IMU, battery system, and an onboard computer such as a Raspberry Pi 5.
