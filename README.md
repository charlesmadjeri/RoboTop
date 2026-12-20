# Tek5: SO-ARM101 pick & place

Simulation, IK, perception and pick & place on the SO-ARM101 arm, with ROS 2 Jazzy and MuJoCo.
Project spec: [`docs/SUJET.md`](docs/SUJET.md). All the docs: [`docs/README.md`](docs/README.md).

## Prerequisites

Install [Pixi](https://pixi.sh) 0.84 or newer (already installed: `pixi self-update`), then open a new terminal.

### macOS, Linux

```bash
curl -fsSL https://pixi.sh/install.sh | sh
```

### Windows

Choose native or WSL2:

| | Native (PowerShell or Command Prompt) | WSL2 (Ubuntu) |
|---|---|---|
| RViz | GPU | CPU, slower |
| Setup | Pixi | `wsl --install -d Ubuntu` (admin), then as Linux |
| Python edits | Need `pixi run build` | Taken into account directly |
| Real arm | `COM` port | USB attached with [usbipd-win](https://learn.microsoft.com/windows/wsl/connect-usb) |

Native, in PowerShell:

```powershell
powershell -ExecutionPolicy ByPass -c "irm -useb https://pixi.sh/install.ps1 | iex"
```

WSL2: in Ubuntu, follow [macOS, Linux](#macos-linux).

## Quickstart

```bash
git clone https://github.com/charlesmadjeri/RoboTop.git
cd RoboTop
pixi install
pixi run build
pixi run launch --backend sim
```

Windows: clone in a path without spaces (e.g. `C:\RoboTop`). WSL2: clone in `~/`, not in `/mnt/c/`.

Then see [Run](#run).

## Run

Each terminal starts at the repo root. Terminal 1 runs the stack (driver, robot model, perception, brain), the others are optional.

```bash
pixi run launch          # terminal 1: simulation
pixi run rviz2           # terminal 2: visualization
pixi run python ros2_ws/src/teleoperator/teleoperator/teleoperator_node.py   # terminal 3: keyboard teleoperation
```

For the real arm, replace terminal 1 with `pixi run launch --backend real --port <port> --torque` (see [Real arm](#real-arm)). Without `--torque` the arm ignores commands.

### Keyboard teleoperation

`launch` does not start the teleoperation node, and `ros2 run` cannot: run the script as above. Hold a key to move the end effector, add Shift to move faster.

| Layout | x | y | z |
|---|---|---|---|
| `azerty` | Z / S | Q / D | P / M |
| `qwerty` | W / S | A / D | P / ; |
| `qwertz` | W / S | A / D | P / Ö |

The layout is detected from the system. Keys are read from the focused terminal on Wayland, and from the whole desktop otherwise. To force either one, append for example `--ros-args -p keyboard_layout:=azerty -p input:=terminal` (`input` is `terminal` or `pynput`).

### Move to a point

With the stack running, send a target in meters in the `base_link` frame. The brain logs whether it accepts it.

```bash
pixi run ros2 topic pub --once /go_to_target geometry_msgs/msg/PoseStamped "{header: {frame_id: base_link}, pose: {position: {x: 0.2, y: 0.0, z: 0.1}}}"
```

## Commands

| Command | |
|---|---|
| `pixi run build` | Build `ros2_ws` |
| `pixi run launch --backend sim` | Build and launch the stack in simulation (default backend) |
| `pixi run launch --backend real --port <port>` | Same stack on the real arm |
| `pixi run launch --backend real --port <port> --profile camx` | Real arm with the camera settings of `profiles/camx.json` |
| `pixi run rviz2` | RViz with `ros2_ws/so101.rviz` |
| `pixi shell` | Shell with ROS 2 and the workspace sourced |
| `pixi run ros2 <args>` | Any ROS 2 command |
| `pixi run ros2 run so101_perception grab_frame` | Save a camera frame of the running stack to `frame.png` |
| `pixi run ros2 run so101_perception calibrate_from_arm` | Calibrate the camera by moving the arm ([docs/camera-calibration.md](docs/camera-calibration.md)) |
| `pixi run doctor` | Check the setup, with the fix for each problem |
| `pixi run test` | Unit tests of the driver (real backend on a fake bus), brain, perception and its benchmark, keyboard input, functional test helpers, PR report, profiles and `.claude/tests` |
| `pixi run functional-test` | Start the simulated stack and RViz headless, move the arm, save screenshots in `artifacts/` |
| `pixi run functional-test --scenario pick-and-place --runs <n>` | Respawn the cube at random, run a full pick and place and judge the result ([docs/pick-and-place.md](docs/pick-and-place.md#simulation-test)) |
| `pixi run functional-test --backend fake-real` | Same checks on the real backend with a fake servo bus |
| `pixi run clean` | Delete `ros2_ws/build install log` |
| `pixi add <pkg>`, `pixi add --pypi <pkg>` | Add a dependency, commit `pixi.toml` and `pixi.lock` |

`launch` runs `ros2_ws/src/so101_bringup/launch/so101.launch.py`: add your nodes' launch files there.

## RViz

`pixi run rviz2` shows a grid, the robot model (`/robot_description`), the simulation camera (`/external_cam/image_raw`), the perception overlay (`/perception/annotated_image`), the poses of the cube and the drop box, and the estimated end-effector pose (`/end_effector_pose`, green axes). The "Controls" panel has two buttons: "Reset" respawns the cube at random (`/reset_scene`, simulation only) and "Pick and place" calls `/start_pick`. The model is preloaded in `ros2_ws/so101.rviz`, there is nothing to add by hand.

The arm stays "in pieces" until `driver_node` publishes `/joint_states` (see [docs/DRIVER.md](docs/DRIVER.md)).

For kinematics, homing pose, and grasp check rules, see [docs/BRAIN.md](docs/BRAIN.md).

To run a pick and place cycle and its simulation test, see [docs/pick-and-place.md](docs/pick-and-place.md).

## Real arm

In a `pixi shell`, use `lerobot-find-port`, `lerobot-calibrate` and `lerobot-find-cameras` as in the [LeRobot SO-101 guide](https://huggingface.co/docs/lerobot/main/en/so101) (`--robot.type=so101_follower`). Then copy `.env.example` to `.env`, fill in the port, the calibration file and the camera, and:

```bash
export SO101_CALIBRATION_FILE=<calibration file>     # PowerShell: $env:SO101_CALIBRATION_FILE = "<file>"
pixi run doctor                                      # checks them
pixi run launch --backend real --port <port>         # or set SO101_PORT
pixi run launch --backend real --port <port> --camera-index <n>   # USB camera, or set SO101_CAMERA
```

`--camera-index <n>` picks the USB camera of the arm (`-1` disables it). List the indexes with `lerobot-find-cameras`.

`--profile <name>` loads the camera settings of `profiles/<name>.json`: `camera_index`, `camera_width`, `camera_height`, `camera_fourcc`, `camera_fov_deg` and `camera_pose_file`. `--camera-index` still wins over the profile. `profiles/camx.json` is the UGREEN CM678 at 1280x720 in `MJPG` with a 75 degree field of view:

```bash
pixi run launch --backend real --port <port> --profile camx
```

The arm is free by hand and ignores commands by default. Add `--torque` when the arm has to move, for example for `calibrate_from_arm`: it holds the present position, then follows `/joint_command`. Keep the power switch in reach.

Copy it to `profiles/<name>.json` for another camera. `profiles/camx.json` loads `camera_pose.json` from the repo root (a relative `camera_pose_file` resolves from there, the file is gitignored): calibrate first, or the stack stops with a missing pose file. A new camera without a calibration leaves `camera_pose_file` out, but then the camera pose comes from the ArUco tag, never tried on a real camera: until it is, calibrate or no cube position is published ([docs/perception-node.md](docs/perception-node.md)).

- **Linux**: `sudo usermod -aG dialout $USER`, then log out and back in. Use the port's stable name from `ls -l /dev/serial/by-id/`: `/dev/ttyACM0` can change when you plug the arms in another order. Another way to find the port, watch it appear when you plug the USB cable:
  `sudo udevadm monitor --subsystem-match=tty --property | grep --line-buffered -E "(DEVNAME=|ACTION=)"`
- **WSL2**: attach the USB device with [usbipd-win](https://learn.microsoft.com/windows/wsl/connect-usb).

## CI

`.github/workflows/ci.yml` runs on every pull request and on pushes to `dev`. The `unit` job installs the pixi environment as locked in `pixi.lock`, runs `pixi run build`, then `pixi run test`. Run the same two commands locally before you push.

The `functional` job runs `pixi run functional-test` under Xvfb with software rendering (`MUJOCO_GL=egl`). It checks `/joint_states` and `/external_cam/image_raw`, takes a screenshot of RViz and a sim camera frame, commands `shoulder_pan` to 0.5 rad, takes a second pair, and fails when the joint did not move or an image did not change. The screenshots, frames and logs are the `functional-test` artifact of the run. Locally it needs `Xvfb` and ImageMagick (`import`); `--target <rad>` changes the move. The job also runs `functional-test --scenario pick-and-place --runs 3` and fails if one of the 3 cubes is not in the box.

Each pull request from this repository also gets a `CI report` comment: the `PR report` job (`scripts/pr_report`) lists the jobs of the CI run and embeds the RViz and simulated camera screenshots of the functional job (`sim-rviz-before`, `sim-rviz-after`, `sim-camera-before`, `sim-camera-after`, and `sim-rviz-failure` when the run fails). The images are assets of the `ci-screenshots` pre-release, kept 30 days, and each push replaces the previous report comment. Forks get no report.

The same job then runs `pixi run functional-test --backend fake-real`: the real backend (`use_sim:=false`) on a fake servo bus, with a virtual USB camera when the runner can load `v4l2loopback`. What stays untested without the arm is listed in [docs/DRIVER.md](docs/DRIVER.md#not-covered-without-the-arm).

## Troubleshooting

| Symptom | Fix |
|---|---|
| `ros2 topic list` does not see your nodes | Start each terminal with `pixi run` or `pixi shell` |
| Windows: odd `colcon` or `ros2` errors | Move the repo to a short path without spaces, e.g. `C:\RoboTop` |
| Windows: Python edit not taken into account | `pixi run build` (no symlinks on Windows) |
| Windows: firewall popup for `python.exe` | Cancel: ROS 2 only talks on your machine |
| WSL2: RViz is slow | CPU by default. GPU: `GALLIUM_DRIVER=d3d12 pixi run rviz2` (drop it if the view is empty) |
