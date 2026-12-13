from pr_report.collect import collect_workflows
from pr_report.fakes import FakeClient, artifact, job


def run(id, name, created):
    return {"id": id, "name": name, "created_at": created}


def test_only_the_latest_run_of_each_reported_workflow_is_described():
    client = FakeClient(
        {
            "/actions/runs?": {"workflow_runs": [run(1, "CI", "2026-01-01"), run(2, "CI", "2026-01-02"), run(3, "Other", "2026-01-03")]},
            "/jobs": {"jobs": []},
            "/artifacts": {"artifacts": []},
        }
    )
    assert [(w["name"], w["run_id"]) for w in collect_workflows(client, "o/r", "sha")] == [("CI", 2)]


def test_the_report_job_and_expired_artifacts_are_left_out():
    client = FakeClient(
        {
            "/actions/runs?": {"workflow_runs": [run(1, "CI", "2026-01-01")]},
            "/jobs": {"jobs": [job("unit"), job("PR report", "in_progress", None)]},
            "/artifacts": {"artifacts": [artifact(1, "sim-rviz-before.png"), artifact(2, "old.png", expired=True)]},
        }
    )
    [workflow] = collect_workflows(client, "o/r", "sha")
    assert [j["name"] for j in workflow["jobs"]] == ["unit"]
    assert [a["id"] for a in workflow["artifacts"]] == [1]


def test_the_runs_are_asked_for_the_head_commit():
    client = FakeClient({"/actions/runs?": {"workflow_runs": []}})
    collect_workflows(client, "o/r", "abc123")
    assert "head_sha=abc123" in client.calls[0][1]
