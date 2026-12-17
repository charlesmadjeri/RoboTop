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
