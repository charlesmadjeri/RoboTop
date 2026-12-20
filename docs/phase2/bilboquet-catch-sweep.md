# Catch sweep with the two chosen bilboquets (#106)

Scope set by the maintainer: only the Finger Kendama ([Printables 1164125](https://www.printables.com/model/1164125-finger-kendama-ball-and-cup-game)) and the cup and ball game ([MyMiniFactory 3183](https://www.myminifactory.com/object/3d-print-cup-and-ball-game-3183)). Arm: 12 V motors.

Run: `pixi run python sim/experiments/bilboquet_catch.py` (grid) or `... bilboquet_catch.py 2000` (random search, 2000 trials per variant).

## Stand-in geometry (assumption)

Both pages return HTTP 403 to automated reads and the browser extension has no access to them, so the real STL sizes are unknown. The simulation uses parametric stand-ins, to replace by the measured sizes:

| Variant | Stand-in | Ball | String |
|---|---|---|---|
| Finger Kendama | cup radius 16 mm, depth 20 mm | 12 mm radius, 5 g | 15 cm |
| Cup and ball 3183 | spike 5 cm on the handle | 20 mm radius, 20 g | 20 cm |

The cup is a ring of capsules on the `gripper` body, kept vertical at the home pose. The string is the limited range tendon of #103. A cup catch means the ball center is inside the cup and below its rim for the last second. A spike catch is an event: the ball center goes down the spike axis within 10 mm (the ball hole and the spike contact are not modelled).

## Results

- **Positive control** (ball placed in the cup, or dropped along the spike, no motion): catch score 1.00 for both variants, so the test can report a catch.
- **Grid** (freq 0.8, 1.0, 1.3 Hz x amplitude 0.4, 0.6 rad x wrist ratio -0.5, 0, 0.5; one period of `shoulder_lift`/`elbow_flex` then hold): 0 of 18 for each variant.
- **Random search** (freq 0.6 to 2.0 Hz, amplitude 0.2 to 0.8 rad, wrist ratio -1 to 1): 0 of 2000 for each variant.

## Verdict

No catch with an open loop single period motion of three joints. The arm can lift the ball (see the previous sweep), but a catch needs timing that depends on the ball state. Not shown feasible, not ruled out: next steps are a closed loop controller that reads the ball position from the simulation and tracks the ball under the cup, or a trajectory optimiser with more joints (`shoulder_pan` and `wrist_roll` are unused here). The spike variant is the more forgiving one in real life (the ball only needs to come down the axis) but its capture model here is crude.

## Needs input

- Send the real dimensions (cup inner radius and depth, spike length, ball size and mass, string length) of both models, or allow the Claude browser extension on the two sites.
