import math

import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node

from nav2_msgs.action import NavigateToPose


class DeliveryNavigator(Node):

    def __init__(self):
        super().__init__('delivery_navigator')

        self.declare_parameter('x', 0.0)
        self.declare_parameter('y', 0.0)
        self.declare_parameter('yaw', 0.0)

        self._client = ActionClient(
            self,
            NavigateToPose,
            '/navigate_to_pose'
        )

        self.get_logger().info('Waiting for Nav2...')
        self._client.wait_for_server()

        self.send_goal()

    def send_goal(self):
        x = self.get_parameter('x').value
        y = self.get_parameter('y').value
        yaw = self.get_parameter('yaw').value

        goal = NavigateToPose.Goal()

        goal.pose.header.frame_id = 'map'
        goal.pose.header.stamp = self.get_clock().now().to_msg()

        goal.pose.pose.position.x = float(x)
        goal.pose.pose.position.y = float(y)

        goal.pose.pose.orientation.z = math.sin(yaw / 2.0)
        goal.pose.pose.orientation.w = math.cos(yaw / 2.0)

        self.get_logger().info(
            f'Sending delivery goal: x={x:.2f}, y={y:.2f}, yaw={yaw:.2f}'
        )

        future = self._client.send_goal_async(
            goal,
            feedback_callback=self.feedback_callback
        )
        future.add_done_callback(self.goal_response_callback)

    def goal_response_callback(self, future):
        goal_handle = future.result()

        if not goal_handle.accepted:
            self.get_logger().error('Goal rejected by Nav2')
            rclpy.shutdown()
            return

        self.get_logger().info('Goal accepted')

        result_future = goal_handle.get_result_async()
        result_future.add_done_callback(self.result_callback)

    def feedback_callback(self, feedback_msg):
        distance = feedback_msg.feedback.distance_remaining
        self.get_logger().info(
            f'Distance remaining: {distance:.2f} m'
        )

    def result_callback(self, future):
        result = future.result()

        if result.status == 4:
            self.get_logger().info('Delivery destination reached!')
        else:
            self.get_logger().error(
                f'Navigation ended with status {result.status}'
            )

        rclpy.shutdown()


def main(args=None):
    rclpy.init(args=args)
    node = DeliveryNavigator()
    rclpy.spin(node)


if __name__ == '__main__':
    main()
