import json
import urllib.error
import urllib.request
from urllib.parse import quote

from pr_report.github import API, NoRedirect

UPLOADS = "https://uploads.github.com"


class Transport:
    def __init__(self, token: str, opener=None):
        self._headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
        self._opener = opener or urllib.request.build_opener(NoRedirect())
        self._plain = urllib.request.build_opener()

    def download(self, repo: str, artifact_id: int) -> bytes:
        url = f"{API}/repos/{repo}/actions/artifacts/{artifact_id}/zip"
        try:
            self._opener.open(urllib.request.Request(url, headers=self._headers))
        except urllib.error.HTTPError as error:
            if error.code not in (301, 302, 303, 307, 308):
                raise RuntimeError(f"GET {url}: {error.code}") from error
            with self._plain.open(error.headers["Location"]) as response:
                return response.read()
        raise RuntimeError(f"GET {url}: no redirect to the file")

    def upload(self, repo: str, release_id: int, name: str, content: bytes) -> dict:
        url = f"{UPLOADS}/repos/{repo}/releases/{release_id}/assets?name={quote(name)}"
        request = urllib.request.Request(url, data=content, method="POST", headers={**self._headers, "Content-Type": "image/png"})
        try:
            with self._plain.open(request) as response:
                return json.loads(response.read())
        except urllib.error.HTTPError as error:
            raise RuntimeError(f"POST {url}: {error.code} {error.read().decode()}") from error
