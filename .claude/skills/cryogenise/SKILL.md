---
name: cryogenise
description: Work in full autonomy without ever getting stuck on the user, and survive being frozen (cryogenised) by keeping a timer-driven task alive that wakes the agent again. Use when asked to work autonomously, unattended or overnight, to cryogenise, or when about to wait on the user, CI or a long job.
---

# Cryogenise

A session is frozen when the agent ends its turn or waits with nothing running: no one wakes it, and the work stops. In autonomy the agent never relies on the user to thaw it. It keeps something running that wakes it, never waits on an answer, and never takes an action that can hang on a prompt.

## Rules

1. **Always keep a wake-up armed.** Before ending a turn, or waiting on the user, CI, a review or a long job, start a background timer that exits at the deadline: `Bash` with `run_in_background` running `sleep <seconds>; echo wake`, or a `Monitor` until-loop on the awaited condition with a timeout. Foreground `sleep` is blocked. `ScheduleWakeup` or a cron are fine when available. The exit re-invokes the agent. On each wake, check the awaited state, act, and re-arm the timer. Stop re-arming only when the task is finished or the user said stop. Done when a timer is armed at every point the agent could go idle.
2. **Ask without blocking.** Never leave a question that stops the work until answered. Make the reasonable choice, state the assumption in the next message, and carry on; the user corrects it when they return. Send the question as text (and `PushNotification` when it matters), never as a modal the session waits on. Use `AskUserQuestion` only when the user is live in this conversation and a wrong guess is costlier than the wait, and keep a timer armed (rule 1) so the wait cannot freeze the job. When only the user can unblock (auth, a decision, access), park that part, finish the rest, and report it under `needs input:`.
3. **Verify before any action that can hang on a prompt.** In autonomy nobody answers, so these block the session for good unless you know they are allowed:
   - **Reading or writing outside the working directory** (including other repos, `~`, `/tmp`): confirm the path is inside the allowed directories or a granted permission first (read the settings, or try a harmless `ls`). Otherwise copy what you need into `$CLAUDE_JOB_DIR/tmp` through an allowed route, or use `git -C <repo>` on a repo already in scope.
   - **Switching worktrees** (`EnterWorktree`, `cd` into another one): check `git worktree list` and that the target is under the current repo's `.claude/worktrees/` or was created by you this session. Enter the worktree before the first edit, never after a rejected one.
   - **Anything else that prompts**: unfamiliar tools, network hosts, deletes, force-push. If unsure whether it is pre-approved, pick the in-bounds alternative or park it as an open question.

   When a call is denied, do not retry it verbatim: switch to the in-bounds route.
4. **Narrate state.** One line before each action, the result after it, and the next step, so a thawed or watching human sees where the job is.

## Reference

- **Timer length.** Match the wait: about 5 to 10 minutes for CI, longer for a human. A timer is a fallback, not a poll loop: when a harness-tracked task will notify you, use the timer only as the long safety net.
