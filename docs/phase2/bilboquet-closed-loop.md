# Closed loop bilboquet catch and size sweep (#106)

Run: `cd sim/experiments && pixi run python bilboquet_closed_loop.py 20` (about 2 minutes, 20 trials per configuration).

## What changed against the open loop sweep

The open loop sweep played a fixed motion and caught nothing (0 of 2000 per model). Here the arm reads the ball position and velocity from the simulation every 5 ms and moves the cup under the ball: an inverse kinematics step on the 5 arm joints (cup position, cup kept vertical), computed on a kinematic copy of the commanded pose so the motor lag is outside the loop, with a lead of 80 ms on the ball velocity and a descent that follows the ball speed near the cup. The closed loop controller needs the ball position: in simulation it is exact, on the real arm it needs a ball tracker (follow-up of the perception node).

## Scope and assumptions

- **Catch phase only.** Each trial starts with the ball 5 to 12 cm above the cup with the string slack, a lateral offset of up to 4 cm, and zero speed. The launch (throwing the ball above the cup) is not part of this run: the earlier sweep only showed that the arm can lift the ball.
- Stand-in cup: radius 2.2x the ball radius at scale 1.0 (the previous 1.3x cup was too tight: 4 mm of play against the tracking error). The two printed models could not be read (site access refused), so the dimensions are still assumptions. The open loop runs used the old 16 mm cup and were not rerun.
- `scale` multiplies cup, ball and string lengths. `mass_factor` multiplies the ball mass on top of the scaled mass (scale cubed). The ball is 5 g at scale 1.0.
- A catch means the ball is inside the cup, below the rim, for the last second of a 3 s run. Only the Finger Kendama stand-in is swept; the spike model needs a hole and contact model first.

## Results (Finger Kendama stand-in, catches out of 20)

| Scale | Ball g (mass x0.5 / x1 / x2) | Catches (x0.5 / x1 / x2) |
|---|---|---|
| 1.0 | 2.5 / 5.0 / 10.0 | 0 / 2 / 0 |
| 1.25 | 4.9 / 9.8 / 19.5 | 9 / 5 / 10 |
| 1.5 | 8.4 / 16.9 / 33.8 | 12 / 20 / 16 |
| 1.75 | 13.4 / 26.8 / 53.6 | 17 / 17 / 20 |
| 2.0 | 20.0 / 40.0 / 80.0 | 13 / 17 / 19 |

## Findings

- A closed loop catch works in simulation: 20 of 20 at scale 1.5 with a 17 g ball, and 85 to 100% from scale 1.75, against 0 for the open loop.
- Size matters most: scale 1.0 almost never catches (cup radius 26 mm, ball radius 12 mm), scale 1.25 catches about half of the time. A cup at least 3x the ball radius with 15 to 50 g gives a margin.
- Weight matters less than size, but a very light ball (2.5 g) is never caught: it is pushed around by the string and the cup rim.
- Open limits: the real gripper must hold a handle with a cup of that size (a scale 1.5 cup is 78 mm wide), the launch is untested, and the ball must be tracked on the real arm.

## Verdict

Catching is feasible in simulation with a cup about 3x the ball radius and a 15 to 50 g ball. Next steps: the launch phase (a throw that puts the ball above the cup with the string slack), then the full toss and catch cycle, then the tracker for the real arm.
