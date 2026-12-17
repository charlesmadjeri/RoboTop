import io
import urllib.error

import pytest

from pr_report.fakes import Opener, Response
from pr_report.transport import Transport


def redirect(request):
    headers = {"Location": "https://blob.test/file"}
    raise urllib.error.HTTPError(request.full_url, 302, "Found", headers, io.BytesIO())


def test_the_artifact_is_downloaded_from_the_redirect_without_the_token():
    plain = Opener(lambda request: Response(b"png-bytes"))
    transport = Transport("secret", Opener(redirect))
    transport._plain = plain
    assert transport.download("o/r", 5) == b"png-bytes"
    assert plain.requests == ["https://blob.test/file"]


def test_a_download_that_does_not_redirect_is_an_error():
    transport = Transport("secret", Opener(lambda request: Response(b"")))
    with pytest.raises(RuntimeError, match="no redirect"):
        transport.download("o/r", 5)


def test_a_download_refused_by_github_is_an_error():
    def refuse(request):
        raise urllib.error.HTTPError(request.full_url, 404, "Not Found", {}, io.BytesIO())

    with pytest.raises(RuntimeError, match="404"):
        Transport("secret", Opener(refuse)).download("o/r", 5)


def test_the_asset_is_uploaded_as_a_png_with_its_name_in_the_url():
    transport = Transport("secret", Opener(redirect))
    transport._plain = Opener(lambda request: Response(b'{"id": 3}'))
    assert transport.upload("o/r", 9, "a b.png", b"png") == {"id": 3}
    request = transport._plain.requests[0]
    assert request.full_url == "https://uploads.github.com/repos/o/r/releases/9/assets?name=a%20b.png"
    assert request.get_header("Content-type") == "image/png" and request.data == b"png"


def test_an_upload_refused_by_github_is_an_error():
    def refuse(request):
        raise urllib.error.HTTPError(request.full_url, 422, "Unprocessable", {}, io.BytesIO(b"exists"))

    transport = Transport("secret", Opener(redirect))
    transport._plain = Opener(refuse)
    with pytest.raises(RuntimeError, match="422 exists"):
        transport.upload("o/r", 9, "a.png", b"png")
