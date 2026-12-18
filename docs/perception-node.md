# perception_node

Finds the cube and the drop box in the camera image and publishes where they are in the robot frame (`world`).
Nothing in the node touches the simulator: it reads the camera topics only, so the sim and the real arm run the same code.

## Topics

| Topic | Direction | Type | Content |
| --- | --- | --- | --- |
| `/external_cam/image_raw` | subscribed | `sensor_msgs/Image` | rgb8 frame, 10 Hz |
| `/external_cam/camera_info` | subscribed | `sensor_msgs/CameraInfo` | `K` of the camera |
| `/object_position` | published, per frame | `geometry_msgs/PoseStamped` | cube center, frame `world`, stamp of the image (the old stamp while held), `z` = cube plane height |
| `/perception/object_marker` | published, per frame | `visualization_msgs/Marker` | sphere of 3 cm at the cube position, frame `world`, lifetime 1 s so it vanishes once the cube is lost, shown in RViz (`Perceived object marker`) |
| `/perception/annotated_image` | published, per frame | `sensor_msgs/Image` | camera image with the tags, the cube, the box and the camera pose status drawn on it, shown in RViz (`Perception overlay`) |
| `/drop_box_position` | published, per frame | `geometry_msgs/PoseStamped` | drop box base, frame `world`, stamp of the image (the old stamp while held), `z = 0` |

A target that is not seen is held, then dropped, see "Hold, then lost". The orientation is the identity, only the
position is measured. `so101_description` already moves the drop box marker of RViz from `/drop_box_position`.

## Parameters

| Parameter | Default | Meaning |
| --- | --- | --- |
| `camera_pose_file` | empty | JSON file of `calibrate_camera`. Empty: the reference tag if `camera_pose_from_tags`, else the TF `world` to `external_cam_optical_frame` |
| `camera_pose_from_tags` | false (launch: true) | Camera pose from the reference ArUco tag 0, see [perception-tags.md](perception-tags.md). A `camera_pose_file` wins |
| `cube_height` | 0.025 | Plane height used to project the cube pixel, see [perception-projection.md](perception-projection.md) |
| `box_height` | 0.025 | Plane height used to project the drop box pixel |
| `hold_frames` | 5 | Frames a target missing from the image is still published, with its last position |

Without a pose (file missing at start stops the node, TF not yet there only warns every 5 s) nothing is published.
The launch turns `camera_pose_from_tags` on, so the launched stack, simulation included, takes the pose from tag 0 and the TF is the fallback only when the option is off.
On the real arm no printed tag was ever tried (`perception-tags.md`), so without a calibrated pose no position is published and a pick ends in `object_missing`. Calibrate first and pass the file:

```
pixi run launch --backend real --port <port> --profile camx
```

`profiles/camx.json` already holds `"camera_pose_file": "camera_pose.json"`, resolved from the repo root. The same
arguments work with `ros2 launch so101_bringup so101.launch.py use_sim:=false port:=<port> camera_pose_file:=camera_pose.json`.

## How it works

1. `ObjectPublisher` converts each image to rgb8 pixels (`image_message.py`) and takes `K` from `camera_info`.
2. `pipeline.locate` runs `detector.detect` (normalized HSV, [perception-detection.md](perception-detection.md)), then `projection.project_to_plane` on each pixel.
3. The drop box point is moved to `z = 0`: the plane height only serves to project its blob, its base is on the table.
4. The camera pose comes from `camera_pose_source.py`: the file when given, else the reference tag (`camera_pose_from_tags`), else the TF buffer.
5. One `HoldPolicy` per target (`hold_policy.py`) decides what to publish, see below.

## Hold, then lost

A detection can drop for a frame (the arm in front, a glare). The node keeps the last position of each target and:

- **tracking**: the target is seen, its position is published with the stamp of the image.
- **held**: the target is missing, the last position is published again with its original stamp, for `hold_frames` frames.
- **lost**: still missing after `hold_frames` frames, nothing is published until the target is seen again.

The cube and the drop box are held separately. The age of a held position is `now - stamp`, so a consumer reads how old
the position is from the stamp and can refuse one that is too old. Frames without a known camera pose or `K` do not
age a held position. After a recalibration, restart the node: a held position is in the old frame until it is lost.

## Check it

In simulation:

```
pixi run launch
ros2 topic echo --once /drop_box_position    # about x 0.05, y 0.25, z 0
ros2 topic echo --once /object_position      # the cube, it moves at every start (random spawn)
pixi run rviz2                               # the two Pose displays follow the targets
```

Measured on 30 random cube placements of the sim (render, detect, project, compared with `get_object_position()`):
cube error 0.33 cm on average, 0.88 cm at most, no miss. Drop box error 0.12 cm.

## Known limits

- The HSV thresholds of `detection.py` are tuned on the simulated colors only. A real camera frame needs its own tuning.
- The real `K` is an estimate from the field of view, and the pose from the cube places is a few millimeters accurate at best ([camera-calibration.md](camera-calibration.md)).
- The cube must rest on the table: a lifted cube is projected too far from the camera.
- A frame where the arm hides the cube republishes the last cube position for `hold_frames` frames, then publishes nothing.
