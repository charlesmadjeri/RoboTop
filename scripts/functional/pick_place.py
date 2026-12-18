import math
import time

import judge
import rclpy
from geometry_msgs.msg import PoseStamped
from probe import Probe
from rclpy.qos import DurabilityPolicy, QoSProfile
from std_msgs.msg import String
from std_srvs.srv import Trigger

HALF_WIDTH_M = 0.05
MAX_HEIGHT_M = 0.05
HOME_TOLERANCE_RAD = 0.05
PERCEPTION_AGREES_M = 0.015
PERCEPTION_TIMEOUT_S = 15
RESPAWN_TRIES = 3
BRAIN_CATCH_UP_S = 1.5
SETTLE_TIMEOUT_S = 60
HOME_TIMEOUT_S = 30
RUN_TIMEOUT_S = 180
FINISHED = ("IDLE", "ERROR", "EMERGENCY_STOP")


def stamp_s(msg):
    return msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9


def position(msg):
    return (msg.pose.position.x, msg.pose.position.y, msg.pose.position.z)


class PickProbe(Probe):
    def __init__(self):
        super().__init__()
        self.cube = self.box = self.truth_cube = self.truth_box = None
        self.state = ""
        self.history = []
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        for topic, attribute in (
            ("/object_position", "cube"),
            ("/drop_box_position", "box"),
            ("/sim_truth/object_position", "truth_cube"),
            ("/sim_truth/drop_box_position", "truth_box"),
        ):
            self.create_subscription(PoseStamped, topic, lambda msg, name=attribute: setattr(self, name, msg), 1)
        self.create_subscription(String, "/pick_state", self._on_state, latched)
        self._triggers = {name: self.create_client(Trigger, name) for name in ("/start_pick", "/sim_truth/respawn")}

    def _on_state(self, msg):
        self.state = msg.data
        self.history.append(msg.data)

    def call(self, name, alive, timeout=20):
        client = self._triggers[name]
        self.wait_until(client.service_is_ready, timeout, f"service {name}", alive)
        future = client.call_async(Trigger.Request())
        self.wait_until(future.done, timeout, f"answer of {name}", alive)
        return future.result()


def label_kind(label):
    return label.split(":")[0]


def start_cycle(probe, alive):
    def started():
        answer = probe.call("/start_pick", alive)
        return answer.success or label_kind(answer.message) in FINISHED[1:]

    probe.wait_until(started, SETTLE_TIMEOUT_S, "the previous recovery to end and a start to be accepted", alive)


def ended(probe, shots):
    shots.at(probe.state)
    return label_kind(probe.state) in FINISHED and ("HOMING" in probe.history or label_kind(probe.state) != "IDLE")


def perceived(probe):
    return math.dist(position(probe.cube)[:2], position(probe.truth_cube)[:2]) < PERCEPTION_AGREES_M


def place_cube(probe, alive):
    for attempt in range(1, RESPAWN_TRIES + 1):
        probe.call("/sim_truth/respawn", alive)
        respawned = time.time()
        try:
            probe.wait_until(
                lambda: probe.cube and probe.box and stamp_s(probe.cube) > respawned and stamp_s(probe.box) > respawned and perceived(probe),
                PERCEPTION_TIMEOUT_S, "perception to see the new cube and the box", alive,
            )
            probe.spin_for(BRAIN_CATCH_UP_S)
            return attempt - 1
        except TimeoutError:
            seen = None if probe.cube is None else [round(v, 3) for v in position(probe.cube)]
            print(f"  perception does not see the cube at {[round(v, 3) for v in position(probe.truth_cube)]} (sees {seen}), try {attempt}/{RESPAWN_TRIES}")
    raise RuntimeError(f"perception never agreed with the position of the cube in {RESPAWN_TRIES} tries")


def run_once(probe, home, shots, alive):
    skipped = place_cube(probe, alive)
    probe.history.clear()
    start_xyz = position(probe.truth_cube)
    perceived_xyz = position(probe.cube)
    began = time.monotonic()
    start_cycle(probe, alive)
    probe.wait_until(lambda: ended(probe, shots), RUN_TIMEOUT_S, "the cycle to end", alive)
    seconds = time.monotonic() - began
    end = time.monotonic() + HOME_TIMEOUT_S
    while time.monotonic() < end and not judge.arm_home(probe.joints, home, HOME_TOLERANCE_RAD):
        probe.spin_for(0.2)
    inside = judge.cube_in_box(position(probe.truth_cube), position(probe.truth_box), HALF_WIDTH_M, MAX_HEIGHT_M)
    at_home = judge.arm_home(probe.joints, home, HOME_TOLERANCE_RAD)
    offset_cm = [round(100 * (c - b), 1) for c, b in zip(position(probe.truth_cube), position(probe.truth_box))]
    moved_cm = round(100 * math.dist(start_xyz, position(probe.truth_cube)), 1)
    trail = [label for index, label in enumerate(probe.history) if index == 0 or label != probe.history[index - 1]]
    return {"skipped": skipped, "trail": trail, "error_cm": round(100 * math.dist(start_xyz[:2], perceived_xyz[:2]), 1), "moved_cm": moved_cm, "state": probe.state, "seconds": seconds, "in_box": inside, "at_home": at_home, "offset_cm": offset_cm, "ok": probe.state == "IDLE" and inside and at_home}


def scenario(runs, min_successes, shots, alive):
    rclpy.init()
    probe = PickProbe()
    try:
        probe.wait_until(lambda: probe.joints and probe.cube and probe.box and probe.state, 90, "the stack to be ready", alive)
        home = {name: value for name, value in probe.joints.items() if name != "gripper"}
        results = []
        for number in range(1, runs + 1):
            result = run_once(probe, home, shots, alive)
            shots.finish(probe.frame)
            results.append(result)
            print(f"run {number}/{runs}: {result['state']} in {result['seconds']:.0f} s, cube in box {result['in_box']} (offset from the box centre {result['offset_cm']} cm, moved {result['moved_cm']} cm), arm at home {result['at_home']}, {'ok' if result['ok'] else 'FAILED'}")
            if not result["ok"]:
                print(f"  perception was {result['error_cm']} cm off at the start, states: {' '.join(result['trail'])}")
        successes = sum(result["ok"] for result in results)
        skipped = sum(result["skipped"] for result in results)
        print(f"pick and place: {successes}/{runs} cubes in the box ({skipped} cubes skipped because perception was more than {PERCEPTION_AGREES_M * 100:.1f} cm off)")
        if successes < min_successes:
            raise RuntimeError(f"{successes}/{runs} runs succeeded, expected at least {min_successes}")
    finally:
        probe.destroy_node()
        rclpy.shutdown()
