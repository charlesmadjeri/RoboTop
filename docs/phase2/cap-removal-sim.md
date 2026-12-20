# Cap removal in MuJoCo (#107)

Run: `pixi run python sim/experiments/cap_removal.py`. MuJoCo 3.17, dt 1 ms, primitives only (bottle cylinder, flanged cap cylinder, mocap tool). The tool is not the arm yet.

## Model

- A `weld` equality between the bottle and the cap is the crimp seal.
- A second `weld`, from a mocap tool to the cap, is the pull.
- A loop deactivates the seal weld when the norm of its translational constraint force exceeds a threshold (20 N here, an assumed value, see #105). The cap is then free.

## Results

Threshold 20 N, tool pulled up at a constant rate:

| Rate (m/s) | Release force (N) | Cap lifted out in 2 s | Stable |
|---|---|---|---|
| 0.005 | 20.1 | no (tool did not travel far enough) | yes |
| 0.02 | 20.8 | no (same) | yes |
| 0.05 | 21.4 | yes | yes |
| 0.1 | 20.3 | yes | yes |
| 0.2 | 21.5 | yes | yes |

## Findings

- A stiff seal (`solref="0.004 1"`, `solimp="0.99 0.999 0.001"`) releases within 7% of the threshold and repeats across pulling rates. With the default soft weld the cap drifts out without ever exceeding the threshold: the release force is then meaningless.
- The release is a script rule, not physics: the threshold must be read in the loop. A `solref` or `solreflimit` joint with a limit force would keep it inside the model, but the force at which MuJoCo constraints "break" is not a built in feature.
- Not simulated: the pry lever geometry (contact between the opener, the cap rim and the neck), the cap deformation, and the pressure of the drink. These need a lever mesh (#104) and are better measured on the real bottle (#109).

## Verdict

Feasible as an "attached until the force exceeds N" cap, enough to test arm trajectories and the torque needed. Not a faithful model of the prying itself. Next step: pull the cap with the SO101 and a tool at the gripper, read the joint torques and compare them with the motor limits of #105.
