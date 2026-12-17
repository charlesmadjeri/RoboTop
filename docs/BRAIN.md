# `so101_brain`

Kinematics, gripper control, and pick-and-place intelligence for the SO-ARM101. Never talks to the hardware or simulator directly: reads `/joint_states` and commands through `/joint_command`.

## Homing pose

- **Rule:** The homing pose (all 5 arm joints + gripper) is captured automatically once from the very first complete `/joint_states` message received when `brain_node` starts.
- **No configuration file:** On the real arm, starting with torque enabled (`--torque`) never jerks the arm toward a stale hardcoded pose. The arm's physical pose at node startup becomes its home position.
- **Safety lock:** All motion and gripper commands are refused until the homing pose has been captured.
- **Smooth return:** Returning to homing (`go_to_homing()`) feeds the stored homing joint angles into the 50 Hz joint interpolator—never a direct jump—and restores the initial gripper opening.
- **Recapture:** Restarting `brain_node` captures a new homing pose from the arm's current position.

## Gripper & grasp check

- **Commands (`/joint_command`):** Sent as a percentage from `0.0` (closed) to `100.0` (open), configured via `gripper_closed_pct` and `gripper_open_pct`.
- **Settling:** After a gripper command, `brain_node` monitors consecutive `/joint_states` readings at 50 Hz without blocking the ROS thread. Motion is considered settled once the angle delta stays within `gripper_settle_tolerance_rad` for `gripper_settle_ticks` ticks (or when `gripper_timeout_ticks` is reached).
- **Grasp check (`is_object_held()`):** Because the jaw enters inside the hollow cube, the outer 5 cm width is not the reference. After closing and settling, the `/joint_states` `gripper` angle (in radians) is compared against `[grasp_min_rad, grasp_max_rad]`. Any reading outside this calibrated range is treated as a missed grasp.

## Pick cycle

`PickCoordinator` (`pick_coordinator.py`) runs one pick per call of `/start_pick` (`std_srvs/Trigger`). It refuses while a cycle runs or before the homing pose is captured. The state is published on `/pick_state` (`std_msgs/String`, latched): `STATE`, or `ERROR:<reason>`.

`/object_position` (frame `world`, identical to `base_link`, other frames are ignored) is kept with its stamp. A position older than `max_object_age_s` is refused.

| State | Does | Next |
| --- | --- | --- |
| `APPROACH` | open the gripper, go above the cube at `approach_height_m` | `DESCEND` once arrived and settled |
| `DESCEND` | go down to `grasp_height_m` | `CLOSE` |
| `CLOSE` | close the gripper | `CHECK` once settled |
| `CHECK` | grasp check of the gripper | `LIFT` if held, else `OPEN` |
| `LIFT` | go up to `lift_height_m` | `LIFTED` if still held, else `OPEN` |
| `OPEN`, `RISE` | open, go up to `retreat_height_m` | `WAIT_FRESH` |
| `WAIT_FRESH` | wait for a `/object_position` stamped after the rise | `APPROACH` again, next yaw |

`LIFTED` hands over to the place half in the same tick, `ERROR` is the other end state. Reasons: `object_missing`, `object_stale`, `ik_unreachable`, `move_timeout`, `object_not_refreshed`, `grasp_retries_exhausted`.

The cube looks the same every 90 degrees and perception gives no yaw. Attempt 0 uses the neutral wrist roll, attempt n turns it by `n * yaw_step_deg` modulo 90 degrees, set after the IK (the IK only places the TCP) and kept inside the joint limits.

| Parameter | Default | Meaning |
| --- | --- | --- |
| `approach_height_m` | 0.08 | TCP height above the table while approaching |
| `grasp_height_m` | 0.02 | TCP height to close the jaw, to measure on the arm: the jaw enters the cube, the TCP is not its center |
| `lift_height_m` | 0.10 | TCP height after the grasp |
| `retreat_height_m` | 0.15 | TCP height after a miss, to see the cube again |
| `max_attempts` | 10 | Grasp attempts before `grasp_retries_exhausted` |
| `yaw_step_deg` | 20 | Wrist roll step between attempts |
| `max_object_age_s` | 1.0 | Oldest accepted `/object_position` |
| `refresh_timeout_s` | 5.0 | Wait for a fresh position after a miss |
| `move_timeout_s` | 10.0 | Longest single arm move |

```bash
ros2 service call /start_pick std_srvs/srv/Trigger
ros2 topic echo /pick_state
```

### Place

After `LIFTED`, `place_machine.py` carries the cube over the center of `/drop_box_position` (frame `world`, same age rule as the cube, `max_object_age_s`). The wrist roll of the last pick attempt is kept.

| State | Does | Next |
| --- | --- | --- |
| `TRANSPORT` | go over the box at `hover_height_m` | `DESCEND_BOX` once arrived |
| `DESCEND_BOX` | go down by `drop_descent_m` | `RELEASE` once arrived |
| `RELEASE` | open the gripper, the only place where it opens | `ASCEND` once settled |
| `ASCEND` | go back up to `hover_height_m` | `HOMING` once arrived |
| `HOMING` | return to the homing pose (`go_to_homing`) | `IDLE` once at homing |

`/pick_state` shows these states, then `IDLE`. Reasons added to the errors: `box_missing`, `box_stale`, `homing_refused`, and `move_timeout` and `ik_unreachable` as in the pick.

| Parameter | Default | Meaning |
| --- | --- | --- |
| `hover_height_m` | 0.12 | TCP height over the box: walls 5 cm, the cube hangs 2.5 cm below the TCP, margin (higher is out of reach with the gripper pointing down) |
| `drop_descent_m` | 0.05 | Descent over the box before the release |

## Errors and emergency stop

Every `ERROR:<reason>` of the pick or the place sends the arm back to the homing pose with the gripper open. The reason is logged and stays on `/pick_state` (`ERROR:<reason>`). `/start_pick` is refused until the arm is at homing (or `move_timeout_s` passed), so a new cycle never starts while the arm is still returning. A refused homing (`homing_refused`) is not retried.

`safety_monitor.py` watches `/motor_temperature` (published by the driver, see [DRIVER.md](DRIVER.md)) all the time, also while idle. A motor above `max_motor_temp_c` calls `/set_torque` with `false` (repeated every second until the driver confirms), cancels the cycle without moving to homing, and publishes `EMERGENCY_STOP:hot_motor:<joint>:<celsius>`. After it `/start_pick` is refused: restart the node.

| Parameter | Default | Meaning |
| --- | --- | --- |
| `max_motor_temp_c` | 60.0 | Limit, strictly above it stops the arm |
| `require_temperature` | false (launch: true with `use_sim:=false`) | The real arm must publish temperatures |
| `temperature_timeout_s` | 5.0 | Silence of the temperature topic before `EMERGENCY_STOP:temperature_silent`, only when required. In simulation the driver publishes nothing and this is accepted |
