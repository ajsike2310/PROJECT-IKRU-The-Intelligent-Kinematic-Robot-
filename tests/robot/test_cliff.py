"""
===============================================================================
PROJECT IKRU — CLIFF (TABLE EDGE) SENSOR LIVE TEST
===============================================================================
Connects to the ESP32 Controller via WebSocket and shows the two downward
ultrasonic cliff sensors (front: TRIG 32 / ECHO 33, back: TRIG 4 / ECHO 2).
Prints STOP when a sensor sees a table edge, otherwise safe.
Press Ctrl+C to exit.
===============================================================================
"""

import sys
import time
import json
import argparse
import os

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "software"))
from ikru.net import Diagnosis, find_robot
from ikru.net.netinfo import HUB_ROBOT_IP

try:
    import websocket
except ImportError:
    print("Error: 'websocket-client' is required. Install via: pip install websocket-client")
    sys.exit(1)


def read_cliff(ws, timeout=1.5):
    """Send GET_CLIFF and wait for the {"type":"cliff"} reply, skipping other
    broadcasts. Returns the reply dict, or None on timeout."""
    ws.send("GET_CLIFF")
    deadline = time.time() + timeout
    while time.time() < deadline:
        ws.settimeout(max(0.05, deadline - time.time()))
        try:
            reply = ws.recv()
        except websocket.WebSocketTimeoutException:
            return None
        try:
            data = json.loads(reply)
        except (ValueError, TypeError):
            continue
        if data.get("type") == "cliff":
            return data
    return None


def test_cliff(ip=HUB_ROBOT_IP, port=81):
    result = find_robot([ip], port=port)
    if isinstance(result, Diagnosis):
        print(f"[-] Could not find the robot: {result.message}")
        for hint in result.hints:
            print(f"    -> {hint}")
        return

    ws_url = f"ws://{result.ip}:{port}/"
    try:
        ws = websocket.create_connection(ws_url, timeout=3.0)
    except Exception as e:
        print(f"[-] Found {result.ip} but the WebSocket failed: {e}")
        return

    print(f"[+] Connected to {result.describe()}. Live cliff status (Ctrl+C to exit):\n")
    try:
        while True:
            try:
                state = read_cliff(ws)
                if state is None:
                    text = "no reply from ESP32 (is the cliff firmware flashed?)"
                else:
                    text = (f"FRONT: {'STOP' if state['front'] else 'safe'} ({state['front_cm']:5.1f} cm, limit {state['front_limit_cm']:.1f})   "
                            f"BACK: {'STOP' if state['back'] else 'safe'} ({state['back_cm']:5.1f} cm, limit {state['back_limit_cm']:.1f})")
                print(f"\r  {text}" + " " * 20, end="", flush=True)
            except (websocket.WebSocketConnectionClosedException, ConnectionResetError, OSError):
                print("\n[-] Connection lost, reconnecting...")
                time.sleep(1.0)
                try:
                    ws = websocket.create_connection(ws_url, timeout=3.0)
                except Exception:
                    print("[-] Reconnect failed. Robot may be rebooting.")
                    break
            time.sleep(0.1)
    except KeyboardInterrupt:
        print("\n\n[+] Stopped.")
    finally:
        try:
            ws.close()
        except Exception:
            pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="IKRU Cliff Sensor Live Test")
    parser.add_argument("--ip", default=HUB_ROBOT_IP, help="ESP32 Controller IP")
    parser.add_argument("--port", type=int, default=81, help="WebSocket Port (default: 81)")
    args = parser.parse_args()

    test_cliff(ip=args.ip, port=args.port)
