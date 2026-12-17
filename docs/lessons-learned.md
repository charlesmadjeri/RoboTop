# Lessons learned

Problems met while building the pick and place stack, what caused them and the rule that follows. Newest first.

## The TCP is at the fixed jaw, not between the pads

**Seen:** after the IK pointed the gripper down, the cube was still pushed during the descent.

**Cause:** the TCP frame sits at the fixed jaw and the moving jaw opens about 5 cm to one side. Aiming the TCP at the cube put the fixed jaw on top of it.

**Rule:** aim the point between the pads at the object. The offset is along the jaw opening, which depends on the pan and the wrist roll, so it is recomputed from the forward kinematics of the solution. Also: the arm pans the opposite way to the usual sign, so a second IK start built from `atan2(y, x)` must use `-atan2`; a wrong-sign start made every far target look unreachable.

## The jaw closes to its limit because the cube is not between the pads

**Seen:** in simulation the arm descends, closes the jaw on the cube, then `CHECK` fails, the gripper opens and the arm rises without the cube. It happens on almost every cycle.

**Measured** (one cycle, `/joint_states` gripper angle at each `/pick_state`):

| State | Gripper (rad) |
| --- | --- |
| APPROACH, DESCEND, CLOSE (start) | 1.745 (open) |
| CHECK | -0.174 |
| OPEN | -0.174, then 1.745 |

The jaw reaches -0.1745 at `CHECK`. The grasp check accepts a gripper angle between 0.05 and 0.85 rad (a cube stops the jaw at a positive angle), so -0.174 reads as "closed on nothing" and the cycle retries.

**Second measurement** (same cycle with the simulator truth hook, true cube height next to the gripper angle):

| Attempt | Gripper at CHECK (rad) | Cube height before, after (cm) |
| --- | --- | --- |
| 1 | -0.125 | 2.5, 3.5 |
| 2 | -0.172 | 2.6, 3.2 |
| 3 | -0.1745 | 2.5, 2.5 |

**Cause:** the check is right and the threshold is not the problem. A cube between the pads would stop the jaw at several tenths of a radian, not at its mechanical limit. The jaw closes completely every time, so the cube is not between the pads. In attempt 1 something blocks the jaw 0.05 rad above its limit and the cube rises 1 cm: it is pinched by an edge or dragged, which looks like a hold from outside but is not a grasp. In attempt 3 the jaw closes on nothing and the cube does not move.

**Rule:** measure before blaming the check. A check that rejects a bad grasp is doing its job, and widening its range to stop the retries would accept a cube that is not held. The defect is the approach pose: position-only IK leaves the jaw sideways at the cube (issue #85).

**Next:** fix the approach orientation in issue #85, then measure the gripper angle with a cube really held and set the range from that. Real cube values belong to issue #67.

## A red test must turn CI red

**Seen:** the pick and place step failed with `0/3 runs succeeded` and the CI was still green.

**Cause:** the step had `continue-on-error: true`, added to keep the stack green while the pick did not work yet. Several test folders (perception, benchmark, `.claude/tests`) were also never run by `pixi run test`.

**Rule:** no `continue-on-error` on a test step, ever. A known failure stays red and links its issue. After adding a test, check that CI actually runs it: read the job log, not only the job colour. Setup steps that depend on the runner (virtual camera) may skip with a notice, a test result may not.

## Two nodes declared the same parameter

**Seen:** the `functional` job failed with `ParameterAlreadyDeclaredException` on `move_timeout_s` while the unit tests passed.

**Cause:** the fake node of the tests accepted a second declaration, the real node does not.

**Rule:** a fake must behave like the real class on the contracts that can fail. The fake node now raises on a duplicate declaration, and starting the real node is part of verifying a change that touches parameters.

## An attribute name collided with rclpy

**Seen:** `KeyError: 0` inside the pick and place probe.

**Cause:** the probe stored its service clients in `self._clients`, which `rclpy.node.Node` already uses.

**Rule:** do not name an attribute on a `Node` subclass after a plausible private rclpy attribute (`_clients`, `_services`, `_timers`, `_publishers`). Use a specific name (`_triggers`).

## Falsy zero in an optional argument

**Seen:** `--min-successes 0` behaved like "all must succeed".

**Cause:** `min_successes or runs` treats 0 as missing.

**Rule:** test optional numbers with `is None`.

## The success judge compared the wrong joints

**Seen:** after a failed run the arm was reported not at home although it was.

**Cause:** the recovery opens the gripper, and the judge compared every joint, gripper included, to the home pose.

**Rule:** a judge compares only what the behaviour promises. The arm joints define home, the gripper does not.

## Review and tooling

- `pixi run` rewrites `pixi.lock`. Restore it (`git checkout pixi.lock`) before staging, or the review stamp refuses the tree.
- A new worktree needs `pixi run build` before `pixi run test`, otherwise `so101_description` is not found.
- Run a code review from the worktree of the branch, against the branch target, not from the main checkout against `main`.
- A branch name must follow `<trigram>/#<issue>/<desc>`, so a rebase branch gets the issue number, not a `review/` name.
