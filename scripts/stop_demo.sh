#!/usr/bin/env bash

# Stop only processes used by the delivery-robot demo.

ros2 topic pub \
  --once \
  /cmd_vel \
  geometry_msgs/msg/Twist \
  "{}" >/dev/null 2>&1 || true

pkill -f \
  '[m]ulti_stop_delivery' \
  2>/dev/null || true

pkill -f \
  '[n]avigation_launch.py' \
  2>/dev/null || true

pkill -f \
  '/opt/ros/jazzy/lib/nav2_' \
  2>/dev/null || true

pkill -f \
  '[m]ap_server' \
  2>/dev/null || true

pkill -f \
  '[s]tatic_transform_publisher.*map.*odom' \
  2>/dev/null || true

pkill -f \
  '[d]elivery_robot_description.*sim.launch.py' \
  2>/dev/null || true

pkill -f \
  '[g]z sim' \
  2>/dev/null || true

sleep 3

echo "Delivery demo processes stopped."
