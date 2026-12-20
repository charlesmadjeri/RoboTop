# Bilboquet launch and catch evaluation

Issue #106. Real meshes: Finger Kendama (cup) and cup and ball 3183 (spike, ball with a hole). Both models are Credit, Remix, Noncommercial, so the STL files stay out of git.

## What was built

- The 3183 ball keeps its real hole: the ball mesh is split into convex pieces, the spike is part of the handle collision (capsules from its radius profile).
- The string runs from the handle axis, through the hole mouth, to the ball centre, so the ball hangs on its axis.
- The game has a launch phase: the arm pumps the hanging ball, throws it up, then the closed loop catch controller takes over once the ball is above the rim.
- `sim/experiments/bilboquet_game.py` runs a random search over launch parameters (pump amplitude, frequency and duration, swing, side, lift, throw time) then repeats the best launch 30 times with 4% parameter noise and 4 mm start jitter.

## Results

A catch means: ball touching the gripper, within 0.25 ball radius (spike) or 0.4 (cup) of the axis, and above the handle mid height, held over the last 0.6 s.

| Version | Scale | Mass | String | Launches above rim | Repeat catches |
|---|---|---|---|---|---|
| Cup (Finger Kendama) | 1.0 | 10 g | 10 cm | 350/500 | 0/30 |
| Cup (Finger Kendama) | 1.0 | 10 g | 15 cm | 267/500 | 0/30 |
| Spike 3183 | 1.0 | 30 g | 10 cm | 62/150 | 0/30 |
| Spike 3183 | 1.0 | 30 g | 15 cm | 44/150 | 0/30 |
| Spike 3183 | 1.5 | 40 g | 10 cm | 3/150 | 0/30 |
| Spike 3183 | 1.5 | 40 g | 15 cm | 37/150 | 0/30 |
| Spike 3183 | 2.0 | 60 g | 10 cm | 2/150 | 0/30 |
| Spike 3183 | 2.0 | 60 g | 15 cm | 17/150 | 0/30 |

The cup rows were scored before the above-handle condition was added. A cup ball hanging below cannot touch the small handle, so those rows are not affected.

## Findings

- The launch works: the arm throws the ball up to 27 cm above the rim.
- The cup search finds a launch that catches once, but it does not repeat under small noise.
- The spike never catches. The ball must enter a hole with a mouth radius of about 6 mm at scale 1.0. Drops 4 mm or more off the axis miss the spike.
- Larger scale helps the target but a heavier ball is thrown less high (2 to 3 launches in 150 clear the rim at 1.5 and 2.0 with a 10 cm string).

## Why the spike misses

Measured on 14 random launches (scale 1.0, 10 cm string, spike) at the moment the ball comes down to the spike tip height:

- Lateral offset from the spike axis: 21 to 84 mm. The hole mouth needs under about 6 mm.
- Tilt of the hole axis from vertical: 10 to 60 degrees.
- 16 of 30 launches never bring the ball back down to the tip.

So the controller does not get the spike under the ball, and the ball arrives tilted. The next controller has to target both numbers: predict where the ball crosses the tip height and be there early, and use the taut string to bring the hole axis vertical before the insertion.

## Mistakes found while measuring

- The spike variant was first run without the hole because an edit did not apply. The build info now reports `hole`.
- A first catch test counted a ball hanging below the handle as caught. It now needs the ball above the handle mid height. Earlier spike "catches" (up to 17/30) were this false positive.

## Next

- A catch controller that aligns the hole axis with the spike using the string direction.
- A launch that is a closed loop on the ball, not an open loop pattern.
- Print the cup only after a repeatable cup catch in simulation.
