# Bilboquet with the SO101 in simulation (#106)

Run: `pixi run python sim/experiments/bilboquet_arm.py`. The string is the limited-range tendon of #103 (20 cm), attached from the `gripperframe` site of `so101_new_calib.xml` to a 30 g ball. Open loop test: `shoulder_lift` follows a sinusoid and `elbow_flex` the opposite one, for 4 s, with the stock position actuators (force limit 3.35 N.m in the model).

## Results

| Frequency (Hz) | Amplitude (rad) | Ball peak above the gripper (m) | Fraction of time a motor is saturated |
|---|---|---|---|
| 0.5 | 0.3 | -0.198 | 0.00 |
| 0.5 | 0.6 | -0.194 | 0.01 |
| 1.0 | 0.3 | 0.020 | 0.01 |
| 1.0 | 0.6 | 0.103 | 0.12 |
| 1.5 | 0.3 | -0.157 | 0.03 |
| 1.5 | 0.6 | 0.200 | 1.00 |
| 2.0 | 0.3 | -0.174 | 0.29 |
| 2.0 | 0.6 | 0.010 | 1.00 |
| 3.0 | 0.3 | -0.187 | 1.00 |
| 3.0 | 0.6 | -0.187 | 1.00 |

A positive peak means the ball went above the gripper site: the string went slack and the ball flew.

## Findings

- The arm can throw the ball above the gripper in simulation: at 1 Hz and 0.6 rad the ball rises 10 cm with the motors saturated 12% of the time.
- At 1.5 Hz and above the motors are saturated most of the time, so the motion is limited by the torque and the tracking degrades (the peak is not monotonic).
- The test is open loop and not a catch: there is no cup geometry on the gripper, and no search for a trajectory that brings the ball back into it.

## Verdict

Partly feasible: the arm has the speed to launch a light ball in simulation. A catch is not shown. Next steps: add the cup from #102 on the gripper, optimise a toss and catch trajectory (parameter sweep or a simple optimiser) with the ball position known from the simulation, and check the catch rate over N tries. On the real arm the ball position would need tracking (a perception follow-up), which is out of scope for this study.
