from pr_report.fakes import artifact, job
from pr_report.render import REPORT_MARKER, is_screenshot, job_state, overall_state, render_report

SHA = "abcdef1234567"


def render(workflows):
    return render_report("o/r", SHA, workflows)


def test_a_job_that_is_not_completed_is_running():
    assert job_state(job("a", "in_progress", None)) == "running"


def test_each_conclusion_has_its_state():
    states = [job_state(job("a", conclusion=conclusion)) for conclusion in ("success", "skipped", "cancelled", "failure", "timed_out")]
    assert states == ["passed", "skipped", "cancelled", "failed", "failed"]


def test_a_failure_wins_over_a_running_job_which_wins_over_a_cancelled_one():
    assert overall_state(["passed", "failed", "running"]) == "failed"
    assert overall_state(["passed", "running", "cancelled"]) == "running"
    assert overall_state(["passed", "cancelled"]) == "cancelled"
    assert overall_state(["passed", "skipped"]) == "passed"


def test_only_the_named_screenshots_are_screenshots():
    assert is_screenshot("sim-rviz-before.png") and is_screenshot("sim-camera-after.png")
    assert not is_screenshot("functional-test") and not is_screenshot("sim-rviz-before.png.zip") and not is_screenshot("rviz-before.png")


def test_the_report_starts_with_its_marker_the_overall_state_and_the_short_commit():
    report = render([{"name": "CI", "run_id": 9, "jobs": [job("unit"), job("functional", conclusion="failure")], "artifacts": []}])
    assert report.startswith(REPORT_MARKER)
    assert "## CI report ❌ failed" in report and "Commit `abcdef1`" in report
    assert "| [unit](https://example.test/unit) | ✅ passed |" in report
    assert "Screenshots" not in report


def test_a_screenshot_is_embedded_when_it_has_an_image_url_and_linked_to_its_artifact():
    shot = {**artifact(5, "sim-rviz-before.png"), "image_url": "https://assets.test/a.png"}
    report = render([{"name": "CI", "run_id": 9, "jobs": [], "artifacts": [shot]}])
    assert '<img src="https://assets.test/a.png" alt="sim-rviz-before.png" width="360">' in report
    assert 'href="https://github.com/o/r/actions/runs/9/artifacts/5"' in report
    assert "**Simulation, RViz**" in report


def test_a_screenshot_without_an_image_url_is_only_a_link():
    report = render([{"name": "CI", "run_id": 9, "jobs": [], "artifacts": [artifact(5, "sim-camera-after.png")]}])
    assert "<img" not in report and ">sim-camera-after.png</a>" in report


def test_screenshots_are_grouped_and_sorted_two_per_row():
    names = ["sim-rviz-after.png", "sim-rviz-before.png", "sim-rviz-failure.png", "sim-camera-before.png"]
    report = render([{"name": "CI", "run_id": 1, "jobs": [], "artifacts": [artifact(i, n) for i, n in enumerate(names)]}])
    assert report.index("Simulation, RViz") < report.index("Simulation, camera")
    assert report.count("<tr>") == 3
    assert report.index("sim-rviz-after.png</a>") < report.index("sim-rviz-before.png</a>")


def test_other_artifacts_are_left_out_of_the_gallery():
    report = render([{"name": "CI", "run_id": 1, "jobs": [], "artifacts": [artifact(1, "functional-test")]}])
    assert "Screenshots" not in report


def test_markdown_in_a_job_name_cannot_break_the_table():
    hostile = {**job("a](https://evil.test) | x"), "html_url": "https://example.test/job"}
    report = render([{"name": "CI", "run_id": 1, "jobs": [hostile], "artifacts": []}])
    assert "](https://evil.test" not in report
    assert report.count("| ✅ passed |") == 1


def test_the_pick_and_place_screenshots_have_their_own_section():
    workflows = [{"name": "CI", "run_id": 1, "jobs": [job("a")], "artifacts": [artifact(1, "sim-pick-rviz-end.png"), artifact(2, "sim-rviz-before.png")]}]
    body = render(workflows)
    assert is_screenshot("sim-pick-camera-end.png")
    assert "**Simulation, pick and place**" in body and "**Simulation, RViz**" in body
    assert body.index("**Simulation, RViz**") < body.index("**Simulation, pick and place**")
