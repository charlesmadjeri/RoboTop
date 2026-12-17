# Lessons learned

Problems met while building the pick and place stack, what caused them and the rule that follows. Newest first.

## The jaw closes to its limit and the grasp check rejects the cube

**Seen:** in simulation the arm descends, closes the jaw on the cube, then `CHECK` fails, the gripper opens and the arm rises without the cube. It happens on almost every cycle.

**Measured** (one cycle, `/joint_states` gripper angle at each `/pick_state`):

| State | Gripper (rad) |
| --- | --- |
| APPROACH, DESCEND, CLOSE (start) | 1.745 (open) |
| CHECK | -0.174 |
| OPEN | -0.174, then 1.745 |

The jaw reaches -0.1745 at `CHECK`. The grasp check accepts a gripper angle between 0.05 and 0.85 rad (a cube stops the jaw at a positive angle), so -0.174 reads as "closed on nothing" and the cycle retries.

**Cause, as far as it is known:** the accepted range was chosen without measuring the simulated cube, and the jaw is commanded to a closing target below the cube width, so it ends at its limit instead of stopping on the cube. Whether the cube is held at that moment (the user sees it locked in the jaw) or squeezed through by the position actuator is not yet established.

**Rule:** never ship a threshold that nobody measured. Log the value the check compares, on the real cube and in simulation, before choosing the range. The grasp check must decide on contact (the jaw stops before its target, or the load rises), not on a fixed angle alone.

**Next:** measure the gripper angle and the jaw load with the cube held, set the range from that, and re-run `pixi run functional-test --scenario pick-and-place`. Real cube values belong to issue #67, the simulation grasp to issue #85.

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
