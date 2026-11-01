"""
Offline check of the ProximityMonitor cliff reflex (no robot needed).
The firmware does the stop / back-up / turn itself, so the PC reflex must only
add the face + sound, must never send a move or STOP (that would cancel the
firmware's escape), and must still fire while paused.
Run: python tests/robot/test_cliff_reflex.py   (or pytest)
"""

import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "software"))
from ikru.robot.proximity import ProximityMonitor

MOVES = {"stop", "forward", "backward", "left", "right", "send"}


class FakeRobot:
    connected = True

    def __init__(self, cliff):
        self.cliff = cliff
        self.calls = []

    def get_sensors(self, timeout=0.6):
        return 50.0, self.cliff

    def __getattr__(self, name):
        return lambda *a, **k: self.calls.append(name)


def run(cliff, paused=False):
    robot = FakeRobot(cliff)
    mon = ProximityMonitor(robot, poll_interval=0.02)
    if paused:
        mon.pause()
    mon.start()
    time.sleep(0.4)
    mon.stop()
    return mon, robot.calls


def test_cliff_reflex():
    mon, calls = run(cliff=True, paused=True)
    assert mon.is_cliff()
    assert calls.count("scared") == 1, f"reflex must fire once (rate-limited), even while paused: {calls}"
    assert not MOVES & set(calls), f"PC must not move the robot during the firmware escape: {calls}"
    assert "edge of the table" in mon.get_sensor_context()


def test_reflex_once_per_edge():
    robot = FakeRobot(True)
    mon = ProximityMonitor(robot, poll_interval=0.02)
    mon.start()
    time.sleep(0.3)
    robot.cliff = False             # backed away
    time.sleep(0.2)
    mon.last_cliff_time = 0         # skip the 2 s flicker guard for the test
    robot.cliff = True              # a new edge
    time.sleep(0.2)
    mon.stop()
    assert robot.calls.count("scared") == 2, robot.calls


def test_no_cliff():
    mon, calls = run(cliff=False)
    assert not mon.is_cliff()
    assert "scared" not in calls


if __name__ == "__main__":
    test_cliff_reflex()
    test_no_cliff()
    print("cliff reflex OK")
