import re

REPORT_MARKER = "<!-- robotop-ci-report -->"
ICONS = {"passed": "✅", "failed": "❌", "cancelled": "⚪", "skipped": "⏭️", "running": "⏳"}
GROUPS = {"sim-rviz": "Simulation, RViz", "sim-camera": "Simulation, camera", "sim-pick": "Simulation, pick and place"}
SCREENSHOT = re.compile(rf"^({'|'.join(GROUPS)})-[a-z0-9-]+\.png$")
IMAGE_WIDTH = 360
PER_ROW = 2


def is_screenshot(name: str) -> bool:
    return SCREENSHOT.match(name) is not None


def plain(value: str) -> str:
    return re.sub(r"[|\r\n\[\]()<>`*_]", " ", value).strip()


def job_state(job: dict) -> str:
    if job["status"] != "completed":
        return "running"
    return {"success": "passed", "skipped": "skipped", "cancelled": "cancelled"}.get(job["conclusion"], "failed")


def overall_state(states: list) -> str:
    for state in ("failed", "running", "cancelled"):
        if state in states:
            return state
    return "passed"


def jobs_table(workflow: dict) -> str:
    rows = [f"| [{plain(job['name'])}]({job['html_url']}) | {ICONS[job_state(job)]} {job_state(job)} |" for job in workflow["jobs"]]
    return "\n".join([f"### {plain(workflow['name'])}", "", "| Job | Status |", "| --- | --- |", *rows])


def screenshot_cell(artifact: dict, url: str) -> str:
    link = f'<a href="{url}">{artifact["name"]}</a>'
    if artifact.get("image_url") is None:
        return link
    image = f'<img src="{artifact["image_url"]}" alt="{artifact["name"]}" width="{IMAGE_WIDTH}">'
    return f'<a href="{url}">{image}</a><br>{link}'


def screenshot_table(cells: list) -> str:
    cells = [f'<td align="center">{cell}</td>' for _, cell in sorted(cells)]
    rows = [f"<tr>{''.join(cells[start:start + PER_ROW])}</tr>" for start in range(0, len(cells), PER_ROW)]
    return f"<table>{''.join(rows)}</table>"


def screenshot_sections(repo: str, workflows: list) -> list:
    by_group = {}
    for workflow in workflows:
        for artifact in workflow["artifacts"]:
            match = SCREENSHOT.match(artifact["name"])
            if match is not None:
                url = f"https://github.com/{repo}/actions/runs/{workflow['run_id']}/artifacts/{artifact['id']}"
                by_group.setdefault(match.group(1), []).append((artifact["name"], screenshot_cell(artifact, url)))
    return [f"**{label}**\n\n{screenshot_table(by_group[group])}" for group, label in GROUPS.items() if group in by_group]


def render_report(repo: str, sha: str, workflows: list) -> str:
    overall = overall_state([job_state(job) for workflow in workflows for job in workflow["jobs"]])
    sections = [f"{REPORT_MARKER}\n## CI report {ICONS[overall]} {overall}\n\nCommit `{sha[:7]}`", *map(jobs_table, workflows)]
    screenshots = screenshot_sections(repo, workflows)
    if screenshots:
        sections.append("\n\n".join(["### Screenshots", *screenshots]))
    return "\n\n".join(sections) + "\n"
