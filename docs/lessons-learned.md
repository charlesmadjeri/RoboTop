# Lessons learned

What went wrong while building the pick and place, why, and the rule that follows. Grouped by topic, most important first in each group.

## Understand the mechanism before tuning

- **The hollow cube is the design, not an obstacle.** The cube is hollow so that the fixed jaw (where the TCP is) goes down through its openings, then the moving jaw closes on the outside and pinches the wall. I first read it as "the TCP must end up between two pads" and added a sideways offset of 2 cm: the fixed jaw then landed on top of the cube and pushed it, and a long chain of measurements (jaw angle, cube height, tilt) was spent explaining a symptom of a wrong idea. Rule: ask what the hardware was designed to do before measuring how it fails, and when a number looks impossible, question the model of the task first. The offset was removed and 10 of 10 cubes went in the box the same day.
- **A check that rejects a bad grasp is doing its job.** The first suspicion was the jaw-angle range (0.05 to 0.85 rad), which rejected every grasp. Widening it would only have made the arm lift nothing. Measure first: here a held cube and an empty close differ by 0.0003 to 0.0008 rad because the fixed jaw is inside the cube, so the angle cannot tell them apart and the held test moved to perception after the lift (`VERIFY`).
- **Never ship a threshold nobody measured.** Log the value a check compares, in simulation and on the real arm, before choosing the range.

## Measure with a loop that is fast and close to the truth

- **A ROS cycle takes 10 to 45 s; an in-process lab takes seconds.** Driving `SO101Sim` directly (IK, one `send_action` per tick, true cube position) showed in minutes that every wrist roll lifts the cube. Build that loop first.
- **Print what you need to see a failure.** The functional test now prints the offset of the cube from the box, the distance it travelled, the state trail and the perception error of a failed run. With `moved 0.0 cm` on every failure the cause (the arm went to an empty place) was visible at once, where "cube in box False" showed nothing.
- **Compare two setups that should be the same.** A hand-made trace picked 8 of 8 cubes while the test picked 1 of 8. The difference was the camera lag under software rendering, not the arm. Do not trust a test result until a trace of the same thing agrees.
- A sweep on a cube from a script is only valid if every attempt starts from the same arm pose; one "failure" of a lab was just the arm starting from the previous attempt.

## Tests and CI must tell the truth

- **A red test must turn CI red.** The pick and place step failed with `0/3 runs succeeded` and CI stayed green because of `continue-on-error: true`. No `continue-on-error` on a test step, ever; a known failure stays red and links its issue. Setup that depends on the runner (the virtual camera) may skip with a notice, a test result may not.
- **Check that CI actually runs your tests.** Perception (207 tests), the benchmark and `.claude/tests` were never in `pixi run test`. After adding a test, read the job log, not only the job colour. Two of them needed GL libraries that the `unit` job did not install.
- **A fake must behave like the real class where it can fail.** The fake node accepted a second `declare_parameter` of the same name, the real node raises `ParameterAlreadyDeclaredException`; the unit tests passed and the `functional` job failed. The fake now raises too, and starting the real node is part of verifying a change on parameters.
- **A test that waits for perception must wait for agreement, not for a stamp.** A detection stamped after the respawn can still show the old cube when the camera lags. The test now waits until perception is within 1.5 cm of the truth (hook `SO101_SIM_TRUTH`), respawns up to 3 times, and prints and counts the cubes it skipped, so a perception weakness stays visible.
- **Judge what the behaviour promises.** Home is defined by the five arm joints; the recovery opens the gripper, so comparing the gripper joint failed every run.

## Kinematics and the arm

- **A vertical gripper reaches less.** Heights chosen for a tilted gripper (approach 0.10 m, hover 0.20 m) were unreachable upright; every far target ended in `ik_unreachable`. Check the reach over the whole workspace (a grid of targets, tilt and error) before fixing heights: they are now 0.08, 0.10, 0.15 and 0.12 m.
- **Do not trade the pose for the position silently.** The IK now minimises position error plus a small tilt, and `solve_target` refuses a tilt of 34 degrees or more with a message that names the target and the angle.
- **One IK start is not enough.** Starting from the home pose ended in a local minimum for far targets. A second start towards the target (and the right sign of the pan: this arm pans the opposite way, `-atan2(y, x)`) fixed it. A wrong sign made every far target look unreachable.
- **A node parameter overrides the class default.** `grasp_min_rad` was changed in `GripperController` and had no effect because `brain_node` declares its own default (0.05). Search for the parameter name, not only the class.

## Code and Python habits

- **Do not name an attribute after a private attribute of the base class.** `self._clients` on a `Node` collided with rclpy and gave `KeyError: 0`. Use a specific name.
- **Test optional numbers with `is None`.** `min_successes or runs` turned 0 into "all must pass".
- **Pure state machines with a fake node** made the cycle testable without ROS; the price is that every new state (`VERIFY`) needs the fake to simulate what happens in the world (the lifted cube leaves the table).

- **A test that teleports the cube must let every consumer catch up.** The harness saw the new cube on its own subscription and started the cycle, while the brain, busy on a loaded machine, still held the old sample (the cube lying in the box) and sent the arm to the box. Camera frames of each state of failed runs and the arm position from the joint states at `CHECK` showed it in minutes; guessing at the grasp had cost hours.

## Working with the tools

- `pixi run` rewrites `pixi.lock`: restore it (`git checkout pixi.lock`) before staging or the review stamp refuses the tree.
- A new worktree needs `pixi run build` before the tests (`so101_description` is not found otherwise).
- Run a review from the worktree of the branch, against the branch, not from the main checkout against `main`.
- Branch names follow `<trigram>/#<issue>/<desc>`, also for a rebase branch.
- `pkill -f` with a pattern that appears in your own command line kills your shell; write the pattern as `[s]tack.py`.
- Stacked pull requests: each one is based on the previous branch (`gh pr create --base`), CI is waited for on each, and a red base is said plainly instead of hidden.
- Long runs go in the background with their output in a file; poll the file, not the clock.
- When two people open a PR for the same issue, compare the code and the tests, keep the one that is wired in and better covered, port the other's missing test cases and credit them. For #65 the safety monitor of Panini2 (https://github.com/charlesmadjeri/RoboTop/pull/87) is a pure `safety_monitor.py` with five tests; the stack already had the same checks wired into the node with a torque retry, and its tests cover every case of the other, so the stack's version was kept and no code was merged.
