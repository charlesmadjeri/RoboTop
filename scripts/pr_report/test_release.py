from datetime import datetime, timezone

from pr_report.fakes import FakeClient, artifact
from pr_report.release import ensure_release, publish_screenshots

NOW = datetime(2026, 12, 13, tzinfo=timezone.utc).timestamp()
RELEASE = {"id": 9}
ASSETS = "/repos/o/r/releases/9/assets"


class FakeTransport:
    def __init__(self, failing=()):
        self.failing = failing
        self.uploads = []

    def download(self, repo, artifact_id):
        return f"bytes-{artifact_id}".encode()

    def upload(self, repo, release_id, name, content):
        if any(part in name for part in self.failing):
            raise RuntimeError("upload failed")
        self.uploads.append((name, content))
        return {"id": 100, "name": name, "browser_download_url": f"https://assets.test/{name}"}


def workflows(*names):
    return [{"name": "CI", "run_id": 1, "jobs": [], "artifacts": [artifact(5 + i, name) for i, name in enumerate(names)]}]


def publish(client, transport, flows):
    return publish_screenshots(client, transport, "o/r", "4", "abcdef1234567", flows, NOW)


def client_with(assets=()):
    return FakeClient({"/releases/tags/": RELEASE}, {ASSETS: list(assets)})


def test_a_screenshot_is_uploaded_once_and_gets_its_image_url():
    transport = FakeTransport()
    [workflow] = publish(client_with(), transport, workflows("sim-rviz-before.png"))
    assert transport.uploads == [("pr-4-abcdef1-5-sim-rviz-before.png", b"bytes-5")]
    assert workflow["artifacts"][0]["image_url"] == "https://assets.test/pr-4-abcdef1-5-sim-rviz-before.png"


def test_nothing_is_published_without_a_screenshot():
    client, transport = client_with(), FakeTransport()
    flows = workflows("functional-test")
    assert publish(client, transport, flows) == flows and client.calls == [] and transport.uploads == []


def test_an_asset_already_published_is_reused_not_uploaded_again():
    name = "pr-4-abcdef1-5-sim-rviz-before.png"
    transport = FakeTransport()
    [workflow] = publish(client_with([{"id": 1, "name": name, "created_at": "2026-12-12T00:00:00Z", "browser_download_url": "https://assets.test/x"}]), transport, workflows("sim-rviz-before.png"))
    assert transport.uploads == [] and workflow["artifacts"][0]["image_url"] == "https://assets.test/x"


def test_a_failed_upload_leaves_that_screenshot_as_a_link_and_keeps_the_others():
    flows = workflows("sim-rviz-before.png", "sim-camera-before.png")
    [workflow] = publish(client_with(), FakeTransport(failing=["camera"]), flows)
    assert [a["image_url"] is None for a in workflow["artifacts"]] == [False, True]


class ListingTwice(FakeClient):
    def __init__(self, found):
        super().__init__({"/releases/tags/": RELEASE})
        self.found = found
        self.listings = 0

    def list_all(self, path):
        self.listings += 1
        return [] if self.listings == 1 else [self.found]


def test_an_upload_that_lost_a_race_finds_the_asset_another_run_published():
    name = "pr-4-abcdef1-5-sim-rviz-before.png"
    found = {"id": 2, "name": name, "created_at": "2026-12-12T00:00:00Z", "browser_download_url": "https://assets.test/found"}
    [workflow] = publish(ListingTwice(found), FakeTransport(failing=["rviz"]), workflows("sim-rviz-before.png"))
    assert workflow["artifacts"][0]["image_url"] == "https://assets.test/found"


def test_assets_of_an_older_commit_of_the_same_pull_request_are_deleted_but_not_of_another_pull_request():
    old = {"id": 1, "name": "pr-4-1111111-3-a.png", "created_at": "2026-12-12T00:00:00Z"}
    other = {"id": 2, "name": "pr-44-1111111-3-a.png", "created_at": "2026-12-12T00:00:00Z"}
    client = client_with([old, other])
    publish(client, FakeTransport(), workflows("sim-rviz-before.png"))
    assert [c[1] for c in client.calls if c[0] == "DELETE"] == ["/repos/o/r/releases/assets/1"]


def test_assets_older_than_thirty_days_are_deleted():
    stale = {"id": 3, "name": "pr-7-2222222-1-a.png", "created_at": "2026-01-01T00:00:00Z"}
    client = client_with([stale])
    publish(client, FakeTransport(), workflows("sim-rviz-before.png"))
    assert [c[1] for c in client.calls if c[0] == "DELETE"] == ["/repos/o/r/releases/assets/3"]


def test_the_release_is_created_as_a_prerelease_when_it_does_not_exist():
    created = {"id": 7}
    client = FakeClient({"/releases/tags/": RuntimeError("404"), "/releases": created})
    assert ensure_release(client, "o/r") == created
    assert client.calls[1][2]["prerelease"] is True and client.calls[1][2]["tag_name"] == "ci-screenshots"


def test_a_release_created_by_a_concurrent_run_is_read_back():
    answers = iter([RuntimeError("404"), RuntimeError("422"), RELEASE])

    class Racing(FakeClient):
        def rest(self, method, path, body=None):
            answer = next(answers)
            if isinstance(answer, Exception):
                raise answer
            return answer

    assert ensure_release(Racing(), "o/r") == RELEASE
