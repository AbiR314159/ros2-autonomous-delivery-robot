import math
import time

import rclpy
from action_msgs.msg import GoalStatus
from nav2_msgs.action import NavigateToPose
from rclpy.action import ActionClient
from rclpy.node import Node


class DeliveryMission(Node):

    def __init__(self):
        super().__init__('delivery_mission')

        self.client = ActionClient(
            self,
            NavigateToPose,
            '/navigate_to_pose'
        )

        self.home = (-2.0, -0.5, 0.0)
        self.delivery = (0.0, 0.0, 0.0)

        self.stage = 'delivery'
        self.last_feedback_time = 0.0
        self.wait_timer = None

        self.get_logger().info('Waiting for Nav2...')
        self.client.wait_for_server()

        self.get_logger().info('Starting delivery mission')
        self.send_goal(*self.delivery)

    def send_goal(self, x, y, yaw):
        goal = NavigateToPose.Goal()

        goal.pose.header.frame_id = 'map'
        goal.pose.header.stamp = self.get_clock().now().to_msg()

        goal.pose.pose.position.x = x
        goal.pose.pose.position.y = y

        goal.pose.pose.orientation.z = math.sin(yaw / 2.0)
        goal.pose.pose.orientation.w = math.cos(yaw / 2.0)

        if self.stage == 'delivery':
            self.get_logger().info(
                f'Navigating to delivery location ({x:.1f}, {y:.1f})'
            )
        else:
            self.get_logger().info(
                f'Returning home ({x:.1f}, {y:.1f})'
            )

        future = self.client.send_goal_async(
            goal,
            feedback_callback=self.feedback_callback
        )
        future.add_done_callback(self.goal_response_callback)

    def goal_response_callback(self, future):
        goal_handle = future.result()

        if not goal_handle.accepted:
            self.get_logger().error('Navigation goal rejected')
            rclpy.shutdown()
            return

        self.get_logger().info('Goal accepted')

        result_future = goal_handle.get_result_async()
        result_future.add_done_callback(self.result_callback)

    def feedback_callback(self, feedback_msg):
        now = time.monotonic()

        # Log only once per second instead of flooding the terminal.
        if now - self.last_feedback_time >= 1.0:
            distance = feedback_msg.feedback.distance_remaining
            self.get_logger().info(
                f'Distance remaining: {distance:.2f} m'
            )
            self.last_feedback_time = now

    def result_callback(self, future):
        wrapped_result = future.result()

        if wrapped_result.status != GoalStatus.STATUS_SUCCEEDED:
            self.get_logger().error(
                f'Navigation failed with status {wrapped_result.status}'
            )
            rclpy.shutdown()
            return

        if self.stage == 'delivery':
            self.get_logger().info('Package arrived at destination')
            self.get_logger().info('Waiting 3 seconds for pickup...')

            self.stage = 'returning'
            self.wait_timer = self.create_timer(
                3.0,
                self.return_home
            )

        else:
            self.get_logger().info('Returned home successfully')
            self.get_logger().info('DELIVERY MISSION COMPLETE')
            rclpy.shutdown()

    def return_home(self):
        self.wait_timer.cancel()
        self.send_goal(*self.home)


def main(args=None):
    rclpy.init(args=args)

    node = DeliveryMission()

    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
