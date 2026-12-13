# Camera pose from ArUco tags on the table

The cube and the drop box are still found by color (`docs/perception-detection.md`, `hsv_normalized`: the best method
of the benchmark that needs nothing new). The ArUco tags give the camera pose, so no pose file and no TF are needed.

`so101_perception/table_tags.py` reads `DICT_4X4_50` tags with `cv2.aruco`. Each tag has a known size, 80 mm for the
black square (`markers.TAG_SIDE_M`), and lies flat on the table.

| Tag | Id | Where | Used for |
|---|---|---|---|
| Reference | 0 | Fixed, at `tag_layout.REFERENCE_XY` in the robot frame, its top edge toward +y | Camera pose in the robot frame |
| Table tags | 1, 2, 3 | Anywhere in view, flat. The simulation draws them at random at each launch | Accuracy check, shown in the overlay |

## How the pose is found

1. `solvePnP` (`SOLVEPNP_IPPE_SQUARE`) on the 4 corners of tag 0 and its size gives the camera pose in the tag frame.
2. `tag_layout.reference_in_robot()` places that tag in the robot frame: `robot_from_camera = robot_from_tag * inverse(camera_from_tag)`.
3. The pose is smoothed (`tag_camera_pose.py`, weight 0.3 per frame) and kept while the tag is hidden. A tag missing from a frame stays in the overlay at its last place for 30 frames (the tags do not move), so the drawing does not flicker.
4. For each table tag seen, its 4 corners are projected on the table with that pose. The mean error of the 4 sides
   against 80 mm is the side error, shown in the overlay. It grows when the pose or the scale is wrong.

The random tags cannot give the robot frame alone: nothing in an image tells where the robot base is relative to tags
spread at random. That is why tag 0 sits at a known place. Its position in the robot frame is the only measure to take.

On the simulated frames (640x480) the camera pose is recovered to 9 mm and 0.6 degree from tag 0, and the side error
of the table tags is 1 to 3 mm.

## Printing and placing the tags

```
pixi run python -m so101_perception.markers plates
```

writes `plates/tag_0.png` to `tag_3.png`. Print each so the black square is 80 mm (the plate with its white margin is
106 mm), matte paper, flat. Stick tag 0 where `tag_layout.REFERENCE_XY` says (measure x and y from the base, the top edge of the tag toward +y), or change the constants to the place
you measured. Tags 1 to 3 are optional, anywhere in view.

## In the simulation

`scene_tek5.xml` has the four plates (`sim/so101_sim/assets/so101/markers/`). Tag 0 is fixed at the layout position.
`SO101Sim.connect()` moves tags 1 to 3 to random places in view, clear of the cube, the box, the base and each other
(`so101_sim/tags.py`), and the cube never lands on tag 0. A test pins tag 0 to `REFERENCE_XY`.

## Use

`camera_pose_from_tags` (launch argument, default `true`) selects it. A `camera_pose_file` still wins, which keeps the
real profile `camx` as it was. With `false` the node reads the TF of the driver as before.

## Limits

- The camera pose needs tag 0 in view at least once: until then nothing is published and the node warns.
- Accuracy at 0.8 m is about 1 cm and 0.5 degree with an 80 mm tag. A larger tag, or a camera closer to it, improves it.
- The intrinsics `K` still come from `camera_info`. The tags could estimate them, it is not done.
- Not run on the real camera: no printed tag was available.
