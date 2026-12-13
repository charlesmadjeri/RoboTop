import os

from pr_report.collect import collect_workflows
from pr_report.comments import repost_comment
from pr_report.github import Client
from pr_report.release import publish_screenshots
from pr_report.render import REPORT_MARKER, render_report
from pr_report.transport import Transport


def main() -> None:
    repo, token, sha, pr = (os.environ[key] for key in ("GITHUB_REPOSITORY", "GH_TOKEN", "HEAD_SHA", "PR_NUMBER"))
    client = Client(token)
    workflows = publish_screenshots(client, Transport(token), repo, pr, sha, collect_workflows(client, repo, sha))
    deleted = repost_comment(client, repo, pr, REPORT_MARKER, render_report(repo, sha, workflows))
    print(f"Posted the report and deleted {deleted} earlier comment(s).")


if __name__ == "__main__":
    main()
