# Contributing

## Project board automation

Every unit of work is a GitHub issue on the [RoboTop board](https://github.com/users/charlesmadjeri/projects/10). The `Project sync` workflow keeps the board in step with issues, branches and PRs. The built-in project workflows add new issues as Backlog and move closed ones to Done.

- An issue gets an assignee: it moves to Ready.
- A branch `<trigram>/#<issue>/<desc>` is pushed: the issue moves to In progress and the first pusher is assigned if nobody is.
- A PR is linked to an issue by its branch name or a closing keyword (`Closes #<issue>`). A draft PR moves the issue to In progress; a PR ready for review moves it to In review, and back to In progress when it returns to draft. An issue the PR only mentions is not moved.
- An issue with sub-issues is never moved by a PR: its sub-issues are. Once all its sub-issues are closed, the parent moves to Done.
- The PR gets the assignees and labels of every issue it mentions.
- A status never moves backward on its own, except when a PR goes back to draft.

Setup, once, by the project owner:

1. In the project settings, Workflows, enable "Auto-add to project" for this repository and "Item closed" set to Done.
2. Create a classic personal access token with the `project` scope (fine-grained tokens cannot write user projects).
3. Add it as the repository secret `PROJECT_TOKEN` (repository Settings, Secrets and variables, Actions).

Without the secret, the workflow still assigns people and copies labels, and logs that statuses were left as is.

The sync scripts live in `.github/scripts/project-sync` and their tests run in CI with `node --test '.github/scripts/project-sync/*.test.mjs'`.
