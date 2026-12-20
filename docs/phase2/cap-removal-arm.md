# Cap removal with the SO101 arm (#107)

Run: `pixi run python sim/experiments/cap_removal_arm.py`. MuJoCo 3.17, dt 1 ms, 12 V arm (2.94 N.m motor limit).

## Model

- A pry lever (capsule) is hinged at the bottle rim. The gripper point is pinned to the end of the handle (a `connect` constraint), so the arm pushes the handle up along an arc.
- The cap seal is a stiff joint lock on the hinge. It is released when its constraint torque exceeds a breakaway torque. The breakaway values are the measured range of the crown cap patent (0.80 to 1.33 N.m, see `crown-cap-removal-force.md`) and 2.0 N.m as a margin case.
- The arm follows the arc with the same damped least squares controller as the bilboquet. The pop angle is 0.35 rad. The arc is driven at 0.15 rad/s.
- A first version used joint friction loss as the seal. It resisted with a tiny force and gave the same result for every value, so it was dropped.

## Results (arm at its home pose, lever pointing forward)

| Handle (m) | Breakaway (N.m) | Highest seal torque reached (N.m) | Popped | Worst joint load |
|---|---|---|---|---|
| 0.08 | 0.8, 1.33, 2.0 | 0.80 | no | shoulder lift at 100% |
| 0.12 | 0.8 | 0.81 | yes, 2.4 s | elbow 86% |
| 0.12 | 1.33, 2.0 | 1.30 | no | shoulder lift at 100% |
| 0.20 | 0.8 | 0.81 | yes, 2.4 s | shoulder lift at 100% |
| 0.20 | 1.33 | 1.34 | yes, 2.4 s | shoulder lift at 100% |
| 0.20 | 2.0 | 2.00 | yes, 2.1 s | shoulder lift at 100% |

## Findings

- With a 0.08 m handle the arm cannot go above 0.8 N.m of seal torque at this pose. With 0.12 m it reaches about 1.3 N.m, so it opens only the weakest caps. A 0.20 m handle opens every tested case.
- The limit is the shoulder lift: it sits at its force limit whenever the seal resists more than about 1 N.m, which is the margin the estimate of #105 predicted.
- Not simulated: contact between the opener, the cap rim and the neck, the cap deformation, the bottle pressure, and motor heating (only a load squared figure is logged).

## Next

- Test other bottle positions and approach angles: the pose changes the lever arm on the shoulder.
- Measure the real removal force on one bottle before any print.
