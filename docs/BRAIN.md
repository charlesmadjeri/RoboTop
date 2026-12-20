# `so101_brain`

Kinematics, gripper control, and pick-and-place intelligence for the SO-ARM101. Never talks to the hardware or simulator directly: reads `/joint_states` and commands through `/joint_command`.

## Homing pose

- **Rule:** The homing pose (all 5 arm joints + gripper) is captured automatically once from the very first complete `/joint_states` message received when `brain_node` starts.
- **No configuration file:** On the real arm, starting with torque enabled (`--torque`) never jerks the arm toward a stale hardcoded pose. The arm's physical pose at node startup becomes its home position.
- **Safety lock:** All motion and gripper commands are refused until the homing pose has been captured.
- **Smooth return:** Returning to homing (`go_to_homing()`) feeds the stored homing joint angles into the 50 Hz joint interpolator, never a direct jump, and restores the initial gripper opening.
- **Recapture:** Restarting `brain_node` captures a new homing pose from the arm's current position.

## Gripper & grasp check

- **Commands (`/joint_command`):** Sent as a percentage from `0.0` (closed) to `100.0` (open), configured via `gripper_closed_pct` and `gripper_open_pct`.
- **Settling:** After a gripper command, `brain_node` monitors consecutive `/joint_states` readings at 50 Hz without blocking the ROS thread. Motion is considered settled once the angle delta stays within `gripper_settle_tolerance_rad` for `gripper_settle_ticks` ticks (or when `gripper_timeout_ticks` is reached).
- **Grasp check (`is_object_held()`):** After closing and settling, the `/joint_states` `gripper` angle (in radians) must lie in `[grasp_min_rad, grasp_max_rad]`. The fixed jaw is inside the hollow cube and only the moving jaw closes on the outside, so a held cube barely changes the closed angle: in simulation 0.0003 to 0.0008 rad from an empty close. The lower bound is therefore below the closing limit (`-0.2`) and the check only rejects a jaw blocked far from closed (above `grasp_max_rad`). Whether the cube is really held is decided by `VERIFY` after the lift, see below. The numbers of the real arm are still to measure (issue #67).

## Pick cycle

`PickCoordinator` (`pick_coordinator.py`) runs one pick per call of `/start_pick` (`std_srvs/Trigger`). It refuses while a cycle runs or before the homing pose is captured. The state is published on `/pick_state` (`std_msgs/String`, latched): `STATE`, or `ERROR:<reason>`.

`/object_position` (frame `world`, identical to `base_link`, other frames are ignored) is kept with its stamp. A position older than `max_object_age_s` is refused.

| State | Does | Next |
| --- | --- | --- |
| `APPROACH` | open the gripper, go above the cube at `approach_height_m` | `DESCEND` once arrived and settled |
| `DESCEND` | go down to `grasp_height_m` | `CLOSE` |
| `CLOSE` | close the gripper | `CHECK` once settled |
| `CHECK` | grasp check of the gripper | `LIFT` if held, else `OPEN` |
| `LIFT` | go up to `lift_height_m` | `VERIFY` if still held, else `OPEN` |
| `VERIFY` | wait for a `/object_position` stamped after the lift, at most `VERIFY_TIMEOUT_S` (1 s) | `OPEN` if the cube is still seen within 2 cm of where it was picked (not lifted), else `LIFTED` (moved, hidden by the arm or not seen) |
| `OPEN`, `RISE` | open, go up to `retreat_height_m` | `WAIT_FRESH` |
| `WAIT_FRESH` | wait for a `/object_position` stamped after the rise | `APPROACH` again, next yaw |

`LIFTED` hands over to the place half in the same tick, `ERROR` is the other end state, reasons in [Errors and emergency stop](#errors-and-emergency-stop).

The cube looks the same every 90 degrees and perception gives no yaw. Attempt 0 uses the neutral wrist roll, attempt n turns it by `n * yaw_step_deg` modulo 90 degrees, part of the IK seed (the TCP is a few millimeters off the roll axis) and kept inside the joint limits. The pick and place moves solve with the gripper pointing down, see [pick-and-place.md](pick-and-place.md#inverse-kinematics).

| Parameter | Default | Meaning |
| --- | --- | --- |
| `approach_height_m` | 0.08 | TCP height above the table while approaching |
| `grasp_height_m` | 0.02 | TCP height to close the jaw: the fixed jaw is inside the cube (center at 0.025 m), the moving jaw closes on the outside |
| `lift_height_m` | 0.10 | TCP height after the grasp |
| `retreat_height_m` | 0.15 | TCP height after a miss, to see the cube again |
| `max_attempts` | 10 | Grasp attempts before `grasp_retries_exhausted` |
| `grasp_min_rad`, `grasp_max_rad` | -0.2, 0.85 | Accepted gripper angle after closing, see the grasp check |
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
| `TRANSPORT` | go over the box at `hover_height_m` | `VERIFY_CARRY` once arrived |
| `VERIFY_CARRY` | the arm is now far from the pick place, so the camera sees it: wait for a `/object_position` stamped after the arrival, at most 3 s (the arm is out of the way, the camera may lag) | the pick again (`APPROACH`, next attempt) if the cube is still seen within 2 cm of where it was picked (`cube_left_behind`), else `DESCEND_BOX` |
| `DESCEND_BOX` | go down by `drop_descent_m` | `RELEASE` once arrived |
| `RELEASE` | open the gripper, the only place where it opens | `ASCEND` once settled |
| `ASCEND` | go back up to `hover_height_m` | `HOMING` once arrived |
| `HOMING` | return to the homing pose (`go_to_homing`) | `IDLE` once at homing |

`/pick_state` shows these states, then `IDLE`. `cube_left_behind` is not an error: it counts as a missed grasp (same `max_attempts`, then `grasp_retries_exhausted`).

| Parameter | Default | Meaning |
| --- | --- | --- |
| `hover_height_m` | 0.12 | TCP height over the box: walls 5 cm, the cube hangs 2.5 cm below the TCP, margin (higher is out of reach with the gripper pointing down) |
| `drop_descent_m` | 0.05 | Descent over the box before the release |

## Errors and emergency stop

| Reason | Cause | Check first |
| --- | --- | --- |
| `object_missing` | `/start_pick` with no cube position ever received | perception running, cube in view, camera pose available |
| `object_stale` | last cube position older than `max_object_age_s` | `ros2 topic hz /object_position`, camera lag |
| `object_not_refreshed` | no new position within `refresh_timeout_s` after a miss | cube hidden by the arm or lost |
| `box_missing`, `box_stale` | same two cases for `/drop_box_position` | drop box in view |
| `ik_unreachable` | no solution within 1 cm and 0.6 rad of tilt | target out of reach, heights in the parameter tables |
| `move_timeout` | an arm move took more than `move_timeout_s` | driver alive, torque on (`--torque` on the real arm) |
| `grasp_retries_exhausted` | `max_attempts` missed grasps, left-behind cubes included | cube position error (the hole is 2 cm wide), roll |
| `homing_refused` | the return home was refused | homing pose not captured, not retried |
| `cube_left_behind` | not an error, a missed grasp seen at the box | see [Place](#place) |
| `EMERGENCY_STOP:hot_motor:<joint>:<celsius>` | a motor above `max_motor_temp_c` | let the arm cool, restart the node |
| `EMERGENCY_STOP:temperature_silent` | no `/motor_temperature` for `temperature_timeout_s` on the real arm | driver and bus |

Every `ERROR:<reason>` of the pick or the place sends the arm back to the homing pose with the gripper open. The reason is logged and stays on `/pick_state` (`ERROR:<reason>`). `/start_pick` is refused until the arm is at homing (or `move_timeout_s` passed), so a new cycle never starts while the arm is still returning. A refused homing (`homing_refused`) is not retried.

`safety_monitor.py` watches `/motor_temperature` (published by the driver, see [DRIVER.md](DRIVER.md)) all the time, also while idle. A motor above `max_motor_temp_c` calls `/set_torque` with `false` (repeated every second until the driver confirms), cancels the cycle without moving to homing, and publishes `EMERGENCY_STOP:hot_motor:<joint>:<celsius>`. After it `/start_pick` is refused: restart the node.

| Parameter | Default | Meaning |
| --- | --- | --- |
| `max_motor_temp_c` | 60.0 | Limit, strictly above it stops the arm |
| `require_temperature` | false (launch: true with `use_sim:=false`) | The real arm must publish temperatures |
| `temperature_timeout_s` | 5.0 | Silence of the temperature topic before `EMERGENCY_STOP:temperature_silent`, only when required. In simulation the driver publishes nothing and this is accepted |

## Brain interfaces

`brain_node` also serves teleoperation and moves to a point, with the position-only IK ([pick-and-place.md](pick-and-place.md#inverse-kinematics)).

| Topic | Direction | Type | Content |
| --- | --- | --- | --- |
| `/joint_states` | subscribed | `JointState` | arm pose, first message gives the homing pose |
| `/joint_command` | published | `JointState` | joints from the 50 Hz interpolator, gripper in percent |
| `/instruction_vector` | subscribed | `Vector3Stamped` | teleoperation step, from the teleoperator node |
| `/go_to_target` | subscribed | `PoseStamped` | point in `base_link`, meters |
| `/end_effector_pose` | published | `PoseStamped` | TCP pose from the forward kinematics |

| Parameter | Default | Meaning |
| --- | --- | --- |
| `step_size_m` | 0.01 | Meters per unit of an instruction vector component |
| `max_vector_component` | 3.0 | Each component of an instruction vector is clamped to this |
| `max_joint_step_rad` | 0.015 | Joint step per tick of the interpolator |
