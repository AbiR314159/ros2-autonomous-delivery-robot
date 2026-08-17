#!/usr/bin/env bash

set +e

if [ -f /opt/ros/jazzy/setup.bash ]; then
    source /opt/ros/jazzy/setup.bash
fi

# Best-effort stop command. Never allow ROS CLI to block cleanup.
timeout 2 ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist "{}" >/dev/null 2>&1 || true

PATTERNS=(
    "[m]ulti_stop_delivery"
    "[n]avigation_launch.py"
    "[l]ifecycle_manager_navigation"
    "[c]ontroller_server"
    "[p]lanner_server"
    "[b]ehavior_server"
    "[b]t_navigator"
    "[s]moother_server"
    "[v]elocity_smoother"
    "[c]ollision_monitor"
    "[m]ap_server"
    "[s]tatic_transform_publisher.*map.*odom"
    "[r]os_gz_bridge"
    "[r]obot_state_publisher"
    "[d]elivery_robot_description.*sim.launch.py"
    "[g]z sim"
)

for P in "${PATTERNS[@]}"; do
    pkill -TERM -f "$P" 2>/dev/null || true
done

sleep 2

for P in "${PATTERNS[@]}"; do
    pkill -KILL -f "$P" 2>/dev/null || true
done

echo "Delivery demo processes stopped."
exit 0
