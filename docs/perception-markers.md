# Detecting the cube and the drop box with ArUco markers

`so101_perception/detection.py` reads two ArUco markers (`cv2.aruco`, dictionary `DICT_4X4_50`) from an `rgb8`
frame and returns the pixel `(u, v)` of the center of each, or `None` when the marker is not decoded. The same code
runs on the simulated frames and on the real camera. It replaced the HSV thresholds (benchmark in
`docs/perception-detection.md`): an id cannot be confused with a red decoy or a brown object, and the light does
not change it.

| Target | Id | Plate side | Where |
|---|---|---|---|
| Cube | 7 | 46 mm | Center of the top face, flat |
| Drop box | 3 | 55 mm | Center of the floor of the box, flat |

The plate side includes the white margin (a sixth of the plate on each side), which the detector needs around the
black square. The marker itself is 34.7 mm (cube) and 41.5 mm (box).

## Printing the plates

```
pixi run python -m so101_perception.markers plates
```

writes `plates/cube_marker.png` and `plates/box_marker.png`. Print each at its plate side, matte paper, and stick it
flat with the white margin kept. Glossy paper or a curled plate breaks the decoding under a lamp.

## In the simulation

`scene_tek5.xml` carries the same two plates (`sim/so101_sim/assets/so101/markers/`, written by the command above) as
thin boxes on the cube (a free body, the plate follows it) and in the drop box. The simulated camera is 640x480 by
default, like the driver: a plate is about 24 px wide at 0.7 m, and at 320x240 it is too small to decode.

## From the pixel to the 3D point

The pixel is the center of the plate, so it is projected on the plane of the plate (`CUBE_MARKER_HEIGHT` = 0.051 m,
`DROP_BOX_MARKER_HEIGHT` = 0.005 m, parameters `cube_height` and `box_height` of the node). The published cube point
keeps `z = 0.025` (its center) and the drop box point `z = 0`, as before: only `x, y` come from the camera.
A marker that is not flat or not centered shifts the point by its offset.

## Limits

- Plates that are hidden are lost: the arm over the cube, a jaw over the plate, a blur on a fast move, a plate seen
  too obliquely. The node holds the last position for `hold_frames` frames, then publishes nothing.
- A cube held in the gripper turns its plate away from the camera: in simulation the plate is read in 7 of 12 preset
  poses of `calibrate_from_arm`, with the cube turning with the hand. The calibration from the cube on the table
  (`calibrate_camera`) has no such limit. The simulated test of `calibrate_from_arm` holds the cube upright.
- Frames at 320x240 give no marker. Keep the camera at 640x480 or more.
- Not checked on the real camera: no real frame with the plates was available when this was written.

## Tests

`test/data` holds simulator renders at 640x480 (cube and box, two cube places, cube only, box only, empty, dim light)
and `expected.json`, the plate centers projected through the camera. Regenerate them with
`PYTHONPATH=ros2_ws/src/so101_perception pixi run python ros2_ws/src/so101_perception/test/make_scenes.py`.
`test_detection.py` checks the pixel of each plate, an unknown id, red and brown decoys, a color cast and a covered
plate. `test_markers.py` checks that the printed plates decode to their id.
