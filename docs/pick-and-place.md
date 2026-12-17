# Pick and place

One cycle: the camera finds the cube and the drop box, the arm picks the cube, drops it in the box and returns to the homing pose. Everything runs in `so101_brain` (`pick_coordinator.py`), the positions come from `perception_node` and the arm from `driver_node`. The states and every parameter are in [BRAIN.md](BRAIN.md).

## Start a cycle

```bash
pixi run launch                                    # driver, description, perception and brain
ros2 service call /start_pick std_srvs/srv/Trigger
ros2 topic echo /pick_state
```

`so101_bringup/launch/so101.launch.py` includes the four launch files, so one command starts the stack (`--backend real --port <port>` for the real arm, see the README).

## Interfaces

| Name | Type | Content |
| --- | --- | --- |
| `/start_pick` | service `std_srvs/Trigger` | Starts one cycle. Refused while a cycle or a return to homing runs, before the homing pose is captured, and after an emergency stop |
| `/pick_state` | topic `std_msgs/String`, latched | `APPROACH`, `DESCEND`, `CLOSE`, `CHECK`, `LIFT`, `OPEN`, `RISE`, `WAIT_FRESH`, `TRANSPORT`, `DESCEND_BOX`, `RELEASE`, `ASCEND`, `HOMING`, `IDLE` at the end, `ERROR:<reason>` or `EMERGENCY_STOP:<reason>` |
| `/object_position`, `/drop_box_position` | subscribed, `PoseStamped` in `world` | Cube and box, from perception only |
| `/motor_temperature`, `/set_torque` | subscribed, called | Heat stop above 60 degrees, see [BRAIN.md](BRAIN.md#errors-and-emergency-stop) |

## Check it in simulation

```bash
pixi run functional-test --scenario pick-and-place --runs 10
```

For each run the test respawns the cube at random, waits for perception to see it, calls `/start_pick`, follows `/pick_state` and judges the end: the cube is inside the box footprint, below the walls, and the five arm joints are back at the homing pose. It prints one line per run and the number of cubes in the box. `--min-successes <n>` relaxes the pass rule (default: all runs).

The judge needs the true positions. They are published by a test-only hook (`scripts/functional/sim_truth/sitecustomize.py`, active only with `SO101_SIM_TRUTH=1` in the driver process) as `/sim_truth/object_position` and `/sim_truth/drop_box_position`, with a `/sim_truth/respawn` service. The pipeline never reads them: the position of the cube always comes from perception (`get_object_position()` stays an evaluation tool).

## State of the simulation run

Measured on 10 random cubes: **0 of 10 in the box**. The stack, the cycle, the errors and the return to homing work (every failed run ends at the homing pose); the grasp does not. The ends were `grasp_retries_exhausted` (4), `move_timeout` (5) and `ik_unreachable` (1). Perception is not the cause: it agrees with the true cube position to a few millimeters. On the descent the end effector reaches the cube and pushes it (the cube rises from 2.5 cm to 3.8 cm) instead of entering a diamond tunnel with the jaw: the IK places the TCP position only, so the orientation of the gripper at the cube is whatever the solver returns. A grasp needs an orientation-aware IK and the measured grasp height; this is tracked in issue #85. The CI step runs 3 cubes and is red until they all end in the box: a failing test fails CI. The report comment of the pull request shows RViz at the approach, at the descent and at the end of the first run, and the camera at the end (`sim-pick-*.png`).
