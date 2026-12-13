REPORTED_WORKFLOWS = ("CI",)
REPORT_JOB = "PR report"


def latest_runs(runs: list) -> list:
    latest = {}
    for run in runs:
        known = latest.get(run["name"])
        if run["name"] in REPORTED_WORKFLOWS and (known is None or run["created_at"] > known["created_at"]):
            latest[run["name"]] = run
    return sorted(latest.values(), key=lambda run: run["name"])


def describe_run(client, repo: str, run: dict) -> dict:
    base = f"/repos/{repo}/actions/runs/{run['id']}"
    jobs = client.rest("GET", f"{base}/jobs?per_page=100")["jobs"]
    artifacts = client.rest("GET", f"{base}/artifacts?per_page=100")["artifacts"]
    return {
        "name": run["name"],
        "run_id": run["id"],
        "jobs": [job for job in jobs if job["name"] != REPORT_JOB],
        "artifacts": [artifact for artifact in artifacts if not artifact["expired"]],
    }


def collect_workflows(client, repo: str, sha: str) -> list:
    runs = client.rest("GET", f"/repos/{repo}/actions/runs?head_sha={sha}&per_page=100")["workflow_runs"]
    return [describe_run(client, repo, run) for run in latest_runs(runs)]
