"""Check mission decisions without running Gazebo or a Nav2 action server."""

from concurrent.futures import Future
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from action_msgs.msg import GoalStatus

from delivery_robot_nav import multi_stop_delivery as mission


def resolved(value):
    future = Future()
    future.set_result(value)
    return future


@pytest.fixture
def node():
    return SimpleNamespace(
        route=['room_a', 'home'],
        current_index=0,
        completed=False,
        fail=Mock(),
        get_logger=Mock(),
        create_timer=Mock(),
        continue_mission=Mock(),
        context=Mock(),
    )


def test_rejected_goal_stops_mission(node):
    handle = Mock(accepted=False)
    mission.MultiStopDelivery.goal_response_callback(node, resolved(handle))
    node.fail.assert_called_once()
    assert node.current_index == 0
    handle.get_result_async.assert_not_called()


@pytest.mark.parametrize('status', [GoalStatus.STATUS_ABORTED, GoalStatus.STATUS_CANCELED])
def test_unsuccessful_result_does_not_advance(node, status):
    mission.MultiStopDelivery.result_callback(node, resolved(SimpleNamespace(status=status)))
    node.fail.assert_called_once()
    assert node.current_index == 0
    assert not node.completed
    node.create_timer.assert_not_called()


def test_failed_result_future_does_not_advance(node):
    future = Future()
    future.set_exception(RuntimeError('action transport failed'))
    mission.MultiStopDelivery.result_callback(node, future)
    node.fail.assert_called_once()
    assert node.current_index == 0
    node.create_timer.assert_not_called()


def test_success_advances_then_completes(node):
    result = resolved(SimpleNamespace(status=GoalStatus.STATUS_SUCCEEDED))
    mission.MultiStopDelivery.result_callback(node, result)
    assert node.current_index == 1
    assert not node.completed
    node.create_timer.assert_called_once_with(3.0, node.continue_mission)
    node.context.try_shutdown.assert_not_called()

    mission.MultiStopDelivery.result_callback(node, result)
    assert node.completed
    node.context.try_shutdown.assert_called_once()


@pytest.mark.parametrize(('completed', 'exit_code'), [(False, 1), (True, 0)])
def test_main_reports_mission_outcome(monkeypatch, completed, exit_code):
    node = Mock(completed=completed)
    monkeypatch.setattr(mission, 'MultiStopDelivery', lambda: node)
    monkeypatch.setattr(mission.rclpy, 'init', Mock())
    monkeypatch.setattr(mission.rclpy, 'ok', lambda: False)
    assert mission.main() == exit_code
    node.destroy_node.assert_called_once()
