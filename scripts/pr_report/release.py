import time
from datetime import datetime

from pr_report.render import is_screenshot

RELEASE_TAG = "ci-screenshots"
RETENTION_S = 30 * 24 * 3600


def ensure_release(client, repo: str) -> dict:
    existing = f"/repos/{repo}/releases/tags/{RELEASE_TAG}"
    try:
        return client.rest("GET", existing)
    except RuntimeError:
        created = {
            "tag_name": RELEASE_TAG,
            "name": "CI screenshots",
            "body": "Screenshots embedded in the CI report comments of pull requests. Managed by the PR report job.",
            "prerelease": True,
        }
        try:
            return client.rest("POST", f"/repos/{repo}/releases", created)
        except RuntimeError:
            return client.rest("GET", existing)


def publish_one(context: dict, artifact: dict):
    name = f"{context['prefix']}{artifact['id']}-{artifact['name']}"
    try:
        asset = context["known"].get(name) or upload_or_find(context, name, artifact)
        return artifact["id"], asset["browser_download_url"]
    except RuntimeError as error:
        print(f"Could not embed {artifact['name']}: {error}")
        return artifact["id"], None


def upload_or_find(context: dict, name: str, artifact: dict) -> dict:
    transport, repo, release = context["transport"], context["repo"], context["release"]
    try:
        return transport.upload(repo, release["id"], name, transport.download(repo, artifact["id"]))
    except RuntimeError:
        found = [a for a in context["client"].list_all(f"/repos/{repo}/releases/{release['id']}/assets") if a["name"] == name]
        if not found:
            raise
        return found[0]


def is_outdated(asset: dict, pr: str, prefix: str, now: float) -> bool:
    created = datetime.fromisoformat(asset["created_at"].replace("Z", "+00:00")).timestamp()
    return (asset["name"].startswith(f"pr-{pr}-") and not asset["name"].startswith(prefix)) or now - created > RETENTION_S


def publish_screenshots(client, transport, repo: str, pr: str, sha: str, workflows: list, now: float | None = None) -> list:
    now = time.time() if now is None else now
    wanted = [a for workflow in workflows for a in workflow["artifacts"] if is_screenshot(a["name"])]
    if not wanted:
        return workflows
    release = ensure_release(client, repo)
    assets = client.list_all(f"/repos/{repo}/releases/{release['id']}/assets")
    prefix = f"pr-{pr}-{sha[:7]}-"
    context = {"client": client, "transport": transport, "repo": repo, "release": release, "prefix": prefix, "known": {a["name"]: a for a in assets}}
    urls = dict(publish_one(context, artifact) for artifact in wanted)
    for asset in (a for a in assets if is_outdated(a, pr, prefix, now)):
        client.rest("DELETE", f"/repos/{repo}/releases/assets/{asset['id']}")
    return [{**w, "artifacts": [{**a, "image_url": urls.get(a["id"])} for a in w["artifacts"]]} for w in workflows]
