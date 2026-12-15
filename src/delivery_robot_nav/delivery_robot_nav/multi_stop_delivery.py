import math
import os
import time

import rclpy
import yaml

from ament_index_python.packages import get_package_share_directory
from action_msgs.msg import GoalStatus
from nav2_msgs.action import NavigateToPose
from rclpy.action import ActionClient
from rclpy.executors import ExternalShutdownException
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

        if not self.route:
            raise ValueError('Route must contain at least one destination')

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
        self.completed = False

    def start(self):
        self.get_logger().info('Waiting for Nav2...')
        if not self.client.wait_for_server(timeout_sec=15.0):
            self.fail('Nav2 action server was unavailable for 15 seconds')
            return

        self.get_logger().info(
            'Mission route: ' + ' -> '.join(self.route)
        )

        self.send_current_goal()

    def fail(self, message):
        self.get_logger().error(message)
        self.context.try_shutdown()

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
        try:
            goal_handle = future.result()
        except Exception as exc:
            self.fail(f'Could not send navigation goal: {exc}')
            return

        if not goal_handle.accepted:
            self.fail(f'Nav2 rejected goal for {self.route[self.current_index]}')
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
        try:
            wrapped_result = future.result()
        except Exception as exc:
            self.fail(f'Could not read navigation result: {exc}')
            return

        if wrapped_result.status != GoalStatus.STATUS_SUCCEEDED:
            name = self.route[self.current_index]
            self.fail(f'Navigation to {name} failed with status {wrapped_result.status}')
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
            self.completed = True
            self.context.try_shutdown()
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
    node = None

    try:
        node = MultiStopDelivery()
        node.start()
        if rclpy.ok():
            rclpy.spin(node)
    except (ExternalShutdownException, KeyboardInterrupt):
        pass
    finally:
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()

    return 0 if node is not None and node.completed else 1


if __name__ == '__main__':
    raise SystemExit(main())
