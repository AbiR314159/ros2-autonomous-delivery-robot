#!/usr/bin/env bash

set -eo pipefail

cd "$(dirname "$0")/.."

source /opt/ros/jazzy/setup.bash

if [ ! -f install/setup.bash ]; then
    echo "Workspace has not been built yet."
    echo "Run: colcon build --symlink-install"
    exit 1
fi

source install/setup.bash

ROOT="$(pwd)"

MAP="$ROOT/src/delivery_robot_description/maps/delivery_world_nav.yaml"

PARAMS="$ROOT/src/delivery_robot_nav/config/nav2_params.yaml"

HOME_X=0.0
HOME_Y=0.5


wait_for_topic()
{
    TOPIC="$1"
    LABEL="$2"

    for ATTEMPT in $(seq 1 40)
    do
        if timeout 3 \
            ros2 topic echo \
            "$TOPIC" \
            --once \
            >/dev/null 2>&1
        then
            echo "$LABEL: READY"
            return 0
        fi

        sleep 1
    done

    echo "$LABEL: FAILED"
    return 1
}


wait_for_map_tf()
{
    for ATTEMPT in $(seq 1 30)
    do
        TF_OUTPUT=$(timeout 2 \
            ros2 run tf2_ros tf2_echo \
            map base_link \
            2>&1 || true)

        if echo "$TF_OUTPUT" | grep -q "Translation:"
        then
            echo "TF map -> base_link: READY"
            return 0
        fi

        sleep 1
    done

    echo "TF map -> base_link: FAILED"
    return 1
}


wait_for_nav2()
{
    for ATTEMPT in $(seq 1 30)
    do
        PLANNER=$(
            ros2 lifecycle get \
            /planner_server \
            2>/dev/null || true
        )

        CONTROLLER=$(
            ros2 lifecycle get \
            /controller_server \
            2>/dev/null || true
        )

        BT=$(
            ros2 lifecycle get \
            /bt_navigator \
            2>/dev/null || true
        )

        if echo "$PLANNER" | grep -Eq '^active[[:space:]]+\[3\][[:space:]]*$' && \
           echo "$CONTROLLER" | grep -Eq '^active[[:space:]]+\[3\][[:space:]]*$' && \
           echo "$BT" | grep -Eq '^active[[:space:]]+\[3\][[:space:]]*$'
        then
            echo "Nav2: READY"
            return 0
        fi

        sleep 2
    done

    echo "Nav2: FAILED TO ACTIVATE"
    return 1
}


echo
echo "================================================="
echo "AUTONOMOUS ROS 2 DELIVERY ROBOT"
echo "================================================="


echo
echo "[1/7] Cleaning previous demo processes"

bash scripts/stop_demo.sh \
  >/dev/null 2>&1 || true


echo
echo "[2/7] Starting Gazebo simulation"

nohup ros2 launch \
  delivery_robot_description \
  sim.launch.py \
  > /tmp/delivery_robot_sim.log \
  2>&1 &

if ! wait_for_topic /clock "Simulation clock"
then
    echo "See /tmp/delivery_robot_sim.log"
    exit 1
fi

if ! wait_for_topic /odom "Odometry"
then
    echo "See /tmp/delivery_robot_sim.log"
    exit 1
fi

if ! wait_for_topic /scan "LiDAR"
then
    echo "See /tmp/delivery_robot_sim.log"
    exit 1
fi


echo
echo "[3/7] Starting deterministic map localization"

nohup ros2 run \
  tf2_ros \
  static_transform_publisher \
  --x 0 \
  --y 0 \
  --z 0 \
  --yaw 0 \
  --pitch 0 \
  --roll 0 \
  --frame-id map \
  --child-frame-id odom \
  > /tmp/delivery_robot_tf.log \
  2>&1 &

sleep 2


nohup ros2 run \
  nav2_map_server \
  map_server \
  --ros-args \
  -p yaml_filename:="$MAP" \
  -p use_sim_time:=true \
  > /tmp/delivery_robot_map.log \
  2>&1 &

sleep 3

ros2 lifecycle set \
  /map_server \
  configure \
  >/dev/null

sleep 2

ros2 lifecycle set \
  /map_server \
  activate \
  >/dev/null

if ! wait_for_topic /map "Navigation map"
then
    echo "See /tmp/delivery_robot_map.log"
    exit 1
fi


if ! wait_for_map_tf
then
    echo "TF chain did not become available."
    echo "See:"
    echo "  /tmp/delivery_robot_tf.log"
    echo "  /tmp/delivery_robot_sim.log"
    exit 1
fi


echo
echo "[4/7] Starting Nav2"

nohup ros2 launch \
  nav2_bringup \
  navigation_launch.py \
  params_file:="$PARAMS" \
  use_sim_time:=true \
  autostart:=true \
  use_composition:=False \
  > /tmp/delivery_robot_nav.log \
  2>&1 &

if ! wait_for_nav2
then
    echo "See /tmp/delivery_robot_nav.log"
    exit 1
fi


echo
echo "[5/7] Clearing costmaps"

ros2 service call \
  /global_costmap/clear_entirely_global_costmap \
  nav2_msgs/srv/ClearEntireCostmap \
  "{}" >/dev/null

ros2 service call \
  /local_costmap/clear_entirely_local_costmap \
  nav2_msgs/srv/ClearEntireCostmap \
  "{}" >/dev/null

sleep 3


echo
echo "[6/7] Moving robot to home"

HOME_RESULT=$(timeout 120 \
  ros2 action send_goal \
  /navigate_to_pose \
  nav2_msgs/action/NavigateToPose \
  "{pose: {header: {frame_id: 'map'}, pose: {position: {x: $HOME_X, y: $HOME_Y, z: 0.0}, orientation: {w: 1.0}}}}" \
  2>&1)

echo "$HOME_RESULT" \
  | grep -E \
  "error_code:|error_msg:|Goal finished" \
  || true

if ! echo "$HOME_RESULT" \
    | grep -q \
    "Goal finished with status: SUCCEEDED"
then
    echo "Failed to reach home."
    echo "See /tmp/delivery_robot_nav.log"
    exit 1
fi

echo "Robot is at home."


ros2 service call \
  /global_costmap/clear_entirely_global_costmap \
  nav2_msgs/srv/ClearEntireCostmap \
  "{}" >/dev/null

ros2 service call \
  /local_costmap/clear_entirely_local_costmap \
  nav2_msgs/srv/ClearEntireCostmap \
  "{}" >/dev/null

sleep 3


echo
echo "[7/7] Running delivery mission"
echo

if ros2 run \
  delivery_robot_nav \
  multi_stop_delivery \
  --ros-args \
  -p route:="room_a,room_b,home" \
  2>&1 \
  | tee /tmp/delivery_robot_mission.log &&
    grep -q \
  "MULTI-STOP DELIVERY COMPLETE" \
  /tmp/delivery_robot_mission.log
then
    echo
    echo "================================================="
    echo "DELIVERY DEMO SUCCESSFUL"
    echo "================================================="
    echo
    echo "room_a -> room_b -> home completed."
    echo
    echo "Gazebo and Nav2 remain running."
    echo "Stop them with:"
    echo "  ./scripts/stop_demo.sh"
else
    echo
    echo "DELIVERY MISSION FAILED."
    echo "See:"
    echo "  /tmp/delivery_robot_nav.log"
    echo "  /tmp/delivery_robot_mission.log"
    exit 1
fi
