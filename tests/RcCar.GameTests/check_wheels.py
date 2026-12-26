#!/usr/bin/env python3
"""Check V4 in a fresh Diorama settlement using the RC game-test build."""
import argparse
from math import degrees
from pathlib import Path

import game_test_client

# Level clearing across the river from the spawn point.
START = "position 25 3.3105 28 0"
RADIUS = .240 * .85


def delta(angle):
    return (angle + 180) % 360 - 180


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=Path.home() /
                        "Documents/Timberborn/Mods/RcCar/generated/game-tests")
    directory = parser.parse_args().directory
    directory.mkdir(parents=True, exist_ok=True)

    def send(text):
        return game_test_client.command(directory, text)

    try:
        # Measure actual Unity transforms, including wraparound, over a full revolution.
        for direction in (1, -1):
            send(START)
            start = send("wheels")
            for _ in range(240):
                state = send(f"drive-frame {direction} 0")
                distance = state[2] - start[2]
                expected = degrees(distance / RADIUS)
                for i in range(4, 20, 4):
                    assert abs(state[i]) < .05, state
                    assert abs(delta(state[i+1] - start[i+1] - expected)) < .1, state
                    # V4's 45 parts per wheel share these vertex/normal pairs and materials.
                    assert state[i+2:i+4] == (18119, 10), state
                if direction * expected >= 360:
                    break
            assert direction * expected >= 360, "No full revolution on level ground"
            print(f"All wheels rolled {expected:.2f} degrees over {distance:.4f} units")

        for direction in (1, -1):
            send(START)
            start = send("wheels")
            for steer in (direction, 0):
                for _ in range(120):
                    state = send(f"drive-frame 0 {steer}")
                    assert state[:3] == start[:3], state
                    assert max(abs(state[i]) for i in (12, 16)) < .05, state
                    assert abs(state[4] - state[8]) < .05, state
                    for i in (5, 9, 13, 17):
                        assert abs(delta(state[i] - start[i])) < .1, state
                    if abs(state[4] - 28 * steer) < .05:
                        break
                assert abs(state[4] - 28 * steer) < .05, state
            print(f"Front axle reached {direction * 28} degrees and centered without rear steer or drift")
            for _ in range(200):
                state = send(f"drive-frame 1 {direction}")
                if direction * delta(state[3]) > 5:
                    break
            assert direction * delta(state[3]) > 5 and direction * (state[0] - start[0]) > 0, state
            assert abs(state[12]) < .05 and abs(state[16]) < .05, state
            assert abs(delta(state[5] - state[13])) < .1, state
            print(f"Turning under power passed at yaw {delta(state[3]):.2f}")
    finally:
        send("resume")


if __name__ == "__main__":
    main()
