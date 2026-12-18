# First pick on the real arm

Every number of the pick and place was measured in simulation only ([pick-and-place.md](pick-and-place.md#results-and-limits), issue #67). Follow these steps in order and stop at the first one that fails.

## 1. Before the arm moves

1. `pixi run doctor` is green: port, calibration file, camera ([README](../README.md#real-arm)).
2. Start with the arm free by hand (no `--torque`): `pixi run launch --backend real --port <port> --profile camx`. The homing pose is the pose of the arm when the brain starts, so hold it at the pose you want to return to.
3. `ros2 topic echo --once /motor_temperature` prints every motor. Without it the brain stops with `EMERGENCY_STOP:temperature_silent` after 5 s ([BRAIN.md](BRAIN.md#errors-and-emergency-stop)).

## 2. Camera pose and colors

1. Calibrate the camera pose with `calibrate_from_arm` ([camera-calibration.md](camera-calibration.md#calibrate-from-the-arm)). It needs `--torque`: keep the power switch in reach. Without a pose file no position is published.
2. Put the cube at a place measured with a ruler and compare `ros2 topic echo --once /object_position`. The pick needs a position within about 1.5 cm.
3. Check that the drop box is found and nothing else is reported as a box: a brown object in view is reported as a box ([perception-detection.md](perception-detection.md#real-camera-check)).

## 3. First pick

1. Restart with `--torque`, the power switch in reach, the cube near the center of the table, and the drop box in view.
2. `ros2 topic echo /pick_state` in a second terminal, then `ros2 service call /start_pick std_srvs/srv/Trigger`.
3. Watch `APPROACH` and `DESCEND`: if the fixed jaw lands on the cube instead of inside it, stop with the power switch and recheck step 2 of part 2. Do not widen a threshold.
4. An `ERROR:<reason>` returns the arm home: read the reason in the [error table](BRAIN.md#errors-and-emergency-stop).

## 4. Values to log for issue #67

| Value | Where | Simulation value |
| --- | --- | --- |
| Gripper angle after `CLOSE`, empty and with the cube | `/joint_states` at `CHECK` | 0.0003 to 0.0008 rad apart |
| Best `grasp_height_m` | brain parameter | 0.02 m |
| Heights that stay reachable | `approach`, `lift`, `retreat`, `hover` | 0.08, 0.10, 0.15, 0.12 m |
| Wall thickness of the printed cube | measured | not modelled |
| Perception error across the table, edges included | `/object_position` against a ruler | 0.33 cm average |
