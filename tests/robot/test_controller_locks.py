"""
Offline checks for RobotController's single receive thread (no robot needed):
- streamed sensor state is cached, so get_sensors() makes no network round trip
- older firmware (no streaming) still works through a GET_DISTANCE fallback
- a streaming robot that goes silent is dropped within ~2 s
- sends are never blocked by sensor reads
Run: python tests/robot/test_controller_locks.py   (or pytest)
"""

import json
import os
import queue
import sys
import threading
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "software"))
import websocket
from ikru.robot.controller import RobotController


class FakeWS:
    """Messages put in `inbox` come out of recv(); an empty inbox times out like a real socket."""

    def __init__(self, answer_polls=False):
        self.inbox = queue.Queue()
        self.sent = []
        self.answer_polls = answer_polls

    def send(self, msg):
        self.sent.append(msg)
        if self.answer_polls and msg == "GET_DISTANCE":
            self.inbox.put(json.dumps({"type": "distance", "cm": 33.0}))

    def recv(self):
        try:
            return self.inbox.get(timeout=0.1)
        except queue.Empty:
            raise websocket.WebSocketTimeoutException("timeout")

    def settimeout(self, t):
        pass

    def close(self):
        pass


def connect(ws):
    robot = RobotController(connect_now=False, auto_reconnect=False)
    robot.ws, robot.connected = ws, True
    threading.Thread(target=robot._recv_loop, args=(ws,), daemon=True).start()
    return robot


def test_streamed_state_is_cached():
    ws = FakeWS()
    robot = connect(ws)
    ws.inbox.put(json.dumps({"type": "hello", "uptime_s": 3, "reset_reason": 9}))
    ws.inbox.put(json.dumps({"type": "distance", "cm": 42.0, "cliff": True}))
    time.sleep(0.2)
    t = time.time()
    assert robot.get_sensors() == (42.0, True)
    assert time.time() - t < 0.05, "cached read should be instant"
    assert ws.sent == [], "streaming firmware must not be polled"
    robot.send("HAPPY")
    assert ws.sent == ["HAPPY"]
    robot._running = False


def test_old_firmware_falls_back_to_polling():
    ws = FakeWS(answer_polls=True)
    robot = connect(ws)
    assert robot.get_sensors(timeout=1.0) == (33.0, None)   # no "cliff" key -> None
    assert ws.sent == ["GET_DISTANCE"]
    assert robot.connected, "silence from non-streaming firmware is normal"
    robot._running = False


def test_silent_streaming_robot_is_dropped():
    ws = FakeWS()
    robot = connect(ws)
    robot.STREAM_SILENCE_S = 0.3
    ws.inbox.put(json.dumps({"type": "distance", "cm": 50.0, "cliff": False}))
    time.sleep(1.0)
    assert not robot.connected and robot.ws is None
    assert robot.get_sensors() == (-1.0, None)
    robot._running = False


def test_boot_note():
    robot = RobotController(connect_now=False, auto_reconnect=False)
    assert "BROWNOUT" in robot._boot_note({"uptime_s": 4, "reset_reason": 9})
    assert robot._boot_note({"uptime_s": 900, "reset_reason": 1}) == "robot up 900 s"
    robot._running = False


if __name__ == "__main__":
    test_streamed_state_is_cached()
    test_old_firmware_falls_back_to_polling()
    test_silent_streaming_robot_is_dropped()
    test_boot_note()
    print("controller receive thread OK")
