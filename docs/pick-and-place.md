# Pick and place

One cycle: the camera finds the cube and the drop box, the arm picks the cube with its gripper pointing down, carries it over the box, drops it and returns to the homing pose. All the decisions are taken in `so101_brain`, the positions come from `perception_node` and the arm from `driver_node` (real arm or MuJoCo simulation). The states and the parameters are tabulated in [BRAIN.md](BRAIN.md), the problems met on the way are in [lessons-learned.md](lessons-learned.md).

## Run it

```bash
pixi run launch                                    # driver, description, perception and brain
pixi run ros2 service call /start_pick std_srvs/srv/Trigger   # or the "Pick and place" button of the RViz Controls panel
pixi run ros2 service call /reset_scene std_srvs/srv/Trigger   # or the "Reset" button: new random cube, simulation only
pixi run ros2 topic echo /pick_state
pixi run functional-test --scenario pick-and-place --runs 10   # simulation test, see below
```

`so101_bringup/launch/so101.launch.py` includes the four launch files (`--backend real --port <port> --torque` for the real arm, see the README).

## How it works

```
 camera ──> perception_node ──> /object_position, /drop_box_position (PoseStamped, frame world)
                                        │
 /start_pick ──> PickCoordinator ───────┘      /pick_state (latched)
                   │  observation at each tick: positions, arrived, gripper settled, held
                   ├─ PickMachine   APPROACH DESCEND CLOSE CHECK LIFT VERIFY   (OPEN RISE WAIT_FRESH on a miss)
                   ├─ PlaceMachine  TRANSPORT VERIFY_CARRY DESCEND_BOX RELEASE ASCEND HOMING
                   ├─ Recovery      any ERROR: open the gripper, go home, block /start_pick until home
                   └─ move_tcp(xyz, roll) ──> solve_target ──> 50 Hz joint interpolator ──> /joint_command ──> driver
 SafetyMonitor: /motor_temperature above 60 C ──> /set_torque false and EMERGENCY_STOP, independent of the cycle
```

| Node | Publishes | Subscribes, serves |
| --- | --- | --- |
| `driver_node` | `/joint_states`, `/motor_temperature` (real arm), `/external_cam/image_raw`, `/external_cam/camera_info`, `/tf_static` (sim) | `/joint_command`, `/set_torque`, `/reset_scene` (sim) |
| `perception_node` | `/object_position`, `/drop_box_position`, `/perception/annotated_image`, `/perception/object_marker` | `/external_cam/image_raw`, `/external_cam/camera_info` |
| `brain_node` | `/joint_command`, `/pick_state`, `/end_effector_pose` | `/joint_states`, `/object_position`, `/drop_box_position`, `/motor_temperature`, `/go_to_target`, `/instruction_vector`, `/start_pick`, calls `/set_torque` |

Frames: `world` is the same as `base_link` (the arm base, z up, in meters), `external_cam_optical_frame` is the camera, `gripper_frame_link` is the TCP, on the fixed jaw. Every position of this chain is in `world`. Details: [DRIVER.md](DRIVER.md), [perception-node.md](perception-node.md), [BRAIN.md](BRAIN.md).

| Module (`so101_brain/`) | Responsibility |
| --- | --- |
| `pick_machine.py`, `place_machine.py` | Pure state machines: an `Observation` in, a list of `Move`, `Gripper`, `GoHome` out. No ROS, tested without a node |
| `machine_types.py` | The `Observation` and the actions shared by the two machines, and the test of a cube still seen where it was picked |
| `pick_coordinator.py` | ROS glue: subscriptions, parameters, the observation, the commands of the machines, `/start_pick`, `/pick_state` |
| `object_tracker.py` | Latest `/object_position` and box with their stamps, other frames and old samples dropped |
| `target_move.py`, `arm_kinematics.py` | IK of a move (position and gripper pointing down), refusal of unreachable targets |
| `yaw_schedule.py` | Wrist roll of each grasp attempt |
| `gripper_controller.py` | Gripper command in percent, settling, angle check |
| `recovery.py`, `safety_monitor.py`, `temperature_watch.py` | Return home after an error, heat stop |

## The cube and the gripper

The cube is a 5 cm printed cube, hollow, with diamond tunnels through its faces: a hole about 2 cm wide goes through it from the top. On the SO101 the TCP (`gripper_frame_link`) is on the **fixed jaw**. The grasp is built on that:

1. the gripper is open and points straight down, the TCP above the center of the cube;
2. the arm goes down to `grasp_height_m` (2 cm, the center of the cube is at 2.5 cm): the fixed jaw goes in through the opening;
3. the moving jaw closes on the outside, so the wall of the cube is pinched between the inside and the outside. The cube moves without a strong squeeze on the gripper motor.

The TCP is therefore aimed at the **center** of the cube, not beside it. Shifting the target sideways to put the cube "between the pads" puts the fixed jaw on top of the cube and pushes it: tried, measured and removed (see the lessons).

Perception gives the position of the center (`cube_height` 0.025 m) and no orientation. The cube looks the same every 90 degrees, so the first attempt uses a neutral wrist roll and each retry turns it by `yaw_step_deg`, modulo 90. In simulation the jaw enters at any roll; a retry is for a problem, not the normal path.

## Inverse kinematics

`ArmKinematics.solve_upright` finds the four positioning joints (pan, shoulder, elbow, wrist flex) that put the TCP on the target with the approach axis of the tool (z of the TCP frame) pointing down. The wrist roll does not change that axis and is part of the seed.

- A bounded least squares on the position error plus `TILT_WEIGHT_M_PER_RAD` (0.02 m per rad) times the tilt. Where the arm cannot reach a target upright it tilts a little instead of failing. `solve_target` refuses a tilt of 0.6 rad (34 degrees) or more and a position error of 1 cm or more.
- Two starts, the seed (the current joints) and a guess towards the target (`pan = -atan2(y, x)`: this arm pans the opposite way to the usual sign); the cheaper solution wins. One start from the home pose often ends in a local minimum for far targets.
- A vertical gripper reaches less far and less high than a tilted one, so the heights are low (values in the [BRAIN.md](BRAIN.md#pick-cycle) tables, 0.20 m over the box is out of reach).
- Only the moves that carry a wrist roll (pick and place) are upright. Teleop and `go_to_target` keep the position-only IK (`ArmKinematics.solve`).

## The cycle

The tables are in [BRAIN.md](BRAIN.md#pick-cycle). In short: `APPROACH` above the cube with the gripper open, `DESCEND` through the opening, `CLOSE`, `CHECK`, `LIFT`, `VERIFY`.

**What tells that the cube is held.** Not the jaw angle: with the fixed jaw inside the cube a closed jaw reads 0.0003 to 0.0008 rad from an empty one (about -0.174 rad, the mechanical limit), so `CHECK` only rejects a jaw that stays far open. Perception decides, twice. `VERIFY` right after the lift: a fresh `/object_position` still within 2 cm of where the cube was picked means it stayed on the table (a miss). Right over the cube the arm often hides it, so the answer may be silence, which counts as lifted. `VERIFY_CARRY` at the box: the arm is far from the pick place and the camera sees it, so a cube still seen there was left behind, and the pick starts again from the box. On a miss: `OPEN`, `RISE`, `WAIT_FRESH` for a new detection, `APPROACH` with the next roll, up to `max_attempts` for the two causes together.

**Place** ([BRAIN.md](BRAIN.md#place)): `TRANSPORT` over the center of the box, `VERIFY_CARRY`, `DESCEND_BOX` by 5 cm, `RELEASE` (the only place where the gripper opens), `ASCEND`, `HOMING`. `/pick_state` ends with `IDLE`.

**Errors.** Every `ERROR:<reason>` opens the gripper and returns to the homing pose; `/start_pick` is refused until the arm is home. `EMERGENCY_STOP:<reason>` (a motor above 60 degrees, a silent temperature topic on the real arm) cuts the torque and is final until the node restarts (reasons, causes and what to check: [BRAIN.md](BRAIN.md#errors-and-emergency-stop)).

## Simulation test

```bash
pixi run functional-test --scenario pick-and-place --runs 10
```

For each run: respawn the cube at random, wait until perception reports it within 1.5 cm of its true position (3 respawns at most, each skipped cube is printed and counted), call `/start_pick`, follow `/pick_state`, then judge the end. A run passes when the state is `IDLE`, the cube is inside the footprint of the box and below its walls, and the five arm joints are back at the homing pose. One line per run (final state, duration, offset of the cube from the center of the box, distance the cube travelled), the state trail of a failed run, and the count of cubes in the box. `--min-successes <n>` relaxes the pass rule, the default is all runs. CI runs 3 cubes and fails if one is missing.

- **Truth hook.** The judge needs the true positions. `scripts/functional/sim_truth/sitecustomize.py` (active only with `SO101_SIM_TRUTH=1` in the driver process) publishes `/sim_truth/object_position`, `/sim_truth/drop_box_position` and a `/sim_truth/respawn` service. The pipeline never reads them.
- **Why wait for agreement.** Under software rendering the camera lags: a detection stamped after the respawn can still show the old cube, and the arm then goes to an empty place. The first version of the test did not wait and counted 1 of 8 for a pick that works.
- **Screenshots.** The first run saves RViz at `APPROACH`, `DESCEND` and the end, and the camera at the end (`scripts/functional/shots.py`). CI uploads them as `sim-pick-*.png` and the report comment of the pull request shows them.
- **Fast loop.** To tune a grasp without ROS, drive `SO101Sim` directly: `send_action` once per control tick (0.015 rad per tick), the IK of `solve_upright`, `get_object_position()` as the truth. An attempt takes seconds instead of a full cycle.

## Results and limits

- Simulation, software rendering, a loaded machine: 80 of 80 random cubes in the box (`pixi run functional-test --scenario pick-and-place --runs 80 --min-successes 0`). CI runs 3 cubes and requires all 3.
- The test waits 1.5 s after each respawn so the brain has the new cube: the cube jumps, and a brain still holding the sample of the cube lying in the box sends the arm there (before the wait, 5 to 10 percent of the cycles failed this way, with the cube untouched).
- **Not measured on the real arm.** The grasp height, the closed-jaw reading with a real cube, the wall thickness of the printed cube and the heights above are simulation values (issue #67).
- A cube pushed away instead of lifted is not recognised as left behind (it moved, so it does not sit where it was picked): the cycle then ends with `IDLE` and an empty box. Noticing it needs the load on the jaw, or a camera model of the carried cube.
- Perception gives no yaw. A cube turned so that the jaw does not enter costs retries (about 5 s each) until the roll fits.
- The hole is about 2 cm wide, so the pick needs a position within about 1.5 cm. Perception is usually within a few millimeters but was seen 3.3 cm off at the far right edge of the table (cube at y = -0.23 m). The test skips and counts such cubes instead of hiding them; improving perception there is separate work.
- A cube the camera cannot see (hidden by the arm, outside the view) is never picked: `object_missing`.
- Temperatures and the heat stop belong to the real arm; the simulation publishes none.
