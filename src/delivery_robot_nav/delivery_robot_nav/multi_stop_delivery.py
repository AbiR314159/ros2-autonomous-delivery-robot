import math
import os
import time

import rclpy
import yaml

from ament_index_python.packages import get_package_share_directory
from action_msgs.msg import GoalStatus
from nav2_msgs.action import NavigateToPose
from rclpy.action import ActionClient
from rclpy.node import Node


class MultiStopDelivery(Node):

    def __init__(self):
        super().__init__('multi_stop_delivery')

        self.declare_parameter('route', 'room_a,home')
        route_text = self.get_parameter('route').value

        self.route = [
            stop.strip()
            for stop in route_text.split(',')
            if stop.strip()
        ]

        config_path = os.path.join(
            get_package_share_directory('delivery_robot_nav'),
            'config',
            'destinations.yaml'
        )

        with open(config_path, 'r') as file:
            self.destinations = yaml.safe_load(file)

        for stop in self.route:
            if stop not in self.destinations:
                raise ValueError(
                    f'Unknown destination: {stop}'
                )

        self.client = ActionClient(
            self,
            NavigateToPose,
            '/navigate_to_pose'
        )

        self.current_index = 0
        self.last_feedback_time = 0.0
        self.wait_timer = None

        self.get_logger().info('Waiting for Nav2...')
        self.client.wait_for_server()

        self.get_logger().info(
            'Mission route: ' + ' -> '.join(self.route)
        )

        self.send_current_goal()

    def send_current_goal(self):
        name = self.route[self.current_index]
        destination = self.destinations[name]

        x = float(destination['x'])
        y = float(destination['y'])
        yaw = float(destination['yaw'])

        goal = NavigateToPose.Goal()

        goal.pose.header.frame_id = 'map'
        goal.pose.header.stamp = self.get_clock().now().to_msg()

        goal.pose.pose.position.x = x
        goal.pose.pose.position.y = y

        goal.pose.pose.orientation.z = math.sin(yaw / 2.0)
        goal.pose.pose.orientation.w = math.cos(yaw / 2.0)

        self.get_logger().info(
            f'Navigating to {name}: '
            f'x={x:.2f}, y={y:.2f}, yaw={yaw:.2f}'
        )

        future = self.client.send_goal_async(
            goal,
            feedback_callback=self.feedback_callback
        )

        future.add_done_callback(
            self.goal_response_callback
        )

    def goal_response_callback(self, future):
        goal_handle = future.result()

        if not goal_handle.accepted:
            self.get_logger().error('Goal rejected')
            rclpy.shutdown()
            return

        self.get_logger().info('Goal accepted')

        result_future = goal_handle.get_result_async()
        result_future.add_done_callback(
            self.result_callback
        )

    def feedback_callback(self, feedback_msg):
        now = time.monotonic()

        if now - self.last_feedback_time >= 1.0:
            distance = (
                feedback_msg.feedback.distance_remaining
            )

            name = self.route[self.current_index]

            self.get_logger().info(
                f'{name}: {distance:.2f} m remaining'
            )

            self.last_feedback_time = now

    def result_callback(self, future):
        wrapped_result = future.result()

        if wrapped_result.status != GoalStatus.STATUS_SUCCEEDED:
            self.get_logger().error(
                f'Navigation failed with status '
                f'{wrapped_result.status}'
            )
            rclpy.shutdown()
            return

        name = self.route[self.current_index]

        self.get_logger().info(
            f'Arrived at {name}'
        )

        self.current_index += 1

        if self.current_index >= len(self.route):
            self.get_logger().info(
                'MULTI-STOP DELIVERY COMPLETE'
            )
            rclpy.shutdown()
            return

        self.get_logger().info(
            'Waiting 3 seconds before next stop...'
        )

        self.wait_timer = self.create_timer(
            3.0,
            self.continue_mission
        )

    def continue_mission(self):
        self.wait_timer.cancel()
        self.send_current_goal()


def main(args=None):
    rclpy.init(args=args)

    node = MultiStopDelivery()

    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
