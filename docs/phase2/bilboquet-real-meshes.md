# Closed loop catch on the real bilboquet meshes (#106)

Run: `cd sim/experiments && pixi run python bilboquet_mesh_sweep.py 12`. The STL files go in `sim/so101_sim/assets/bilboquet/` (see the README there). They are not committed: the repo is public and the licenses are not checked.

## What was measured on the real files

| Part | Size (mm) | Notes |
|---|---|---|
| Finger Kendama handle | 30 x 30 x 50 | funnel cup at each end, floor at 17 mm, opening radius 12.8 mm at 25 mm from the waist |
| Finger Kendama ball | 28 | hole of about 3 mm |
| Cup and ball 3183 handle | 57 x 153 x 57 | the end at y = 0 is a flat closed disc (2238 mm2 of flat faces), not an open bowl; a flange of radius 25 mm at y = 107 to 130; spike of about 23 mm at y = 153 |
| Cup and ball 3183 ball | 67 | tapered hole on the y axis |

The 3183 ball is 67 mm wide: heavy and large for the SO101 gripper. Only its spike end is a catching feature.

## Method

- The collision shape of the handle is rebuilt from the real STL: the upper envelope of the surface of revolution (radius against height), simplified to a few segments and turned into rings of capsules. Convex hulls, spheres and a height field were tried first and failed (see below).
- The ball is a sphere of the real outer size, on a 25 cm string (limited range tendon), mass swept. The ball hole is not modelled.
- The handle is rigid on the gripper, lifted 40 mm along its axis so the cup clears the jaws. Jaw and stock gripper collisions are off.
- Controller: the closed loop of the previous run (inverse kinematics on the 5 arm joints, cup under the predicted ball position), with two changes: the cup slows to the ball speed only near the rim, and it holds still once the ball touches the handle.
- Catch: ball touching the handle and within 0.4 ball radius of the axis for the last second of a 3 s run. Each trial starts with the ball 4 to 10 cm above the rim, an offset of up to 3 cm, string slack. The launch is not simulated.

## Results (Finger Kendama, catches out of 12)

Positive control (ball just above the cup): 0.999.

| Scale | 5 g | 15 g | 40 g |
|---|---|---|---|
| 1.0 (real size) | 10 | 10 | 6 |
| 1.5 | 6 | 7 | 8 |
| 2.0 | 3 | 8 | 4 |

## Findings

- The real Finger Kendama at its real size is catchable in simulation by the arm with the closed loop: 10 of 12 with a 5 to 15 g ball. Heavier balls (40 g) are caught less often.
- This reverses the stand-in result of the previous sweep (larger was better). The real cup has a narrow opening (12.8 mm radius for a 14 mm ball) and a funnel that seats the ball; scaling it up makes the ball bounce on the larger arm travel. Treat the stand-in sizes as superseded.
- 12 trials per cell: differences of one or two catches are noise.

## What did not work, and a bug

- Wedge shaped convex hulls of the mesh, a ring of 1600 small spheres and a height field all made the ball creep out of the cup. The cause was mostly a bug, not the contact model: the ball had an explicit inertia without an inertial position, so MuJoCo put its center of mass 0.39 m from the ball. With `ipos` set to zero the funnel holds the ball. Only the capsule rings were kept, they are the cheapest.
- Not done: the 3183 spike (the control fails: the controller keeps chasing a ball that bounces on the flange and the ball is heavy), the ball hole (a spike catch needs it), the launch phase and the real ball tracking.

## Next steps

Spike variant with a ball hole and a controller that holds when the ball is nearly at rest, then the launch and the full toss and catch cycle, then a quick print of the Finger Kendama at scale 1.0 to check the grip on the real gripper (the 30 mm waist fits the jaws).
