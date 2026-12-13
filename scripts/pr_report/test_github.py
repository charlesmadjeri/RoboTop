import io
import json
import urllib.error

import pytest

from pr_report.fakes import Opener, Response
from pr_report.github import Client


def test_a_request_carries_the_token_and_returns_the_json():
    opener = Opener(lambda request: Response(b'{"ok": true}'))
    assert Client("secret", opener).rest("GET", "/x") == {"ok": True}
    request = opener.requests[0]
    assert request.full_url == "https://api.github.com/x" and request.get_header("Authorization") == "Bearer secret"


def test_a_body_is_sent_as_json():
    opener = Opener(lambda request: Response(b"{}"))
    Client("secret", opener).rest("POST", "/x", {"a": 1})
    assert json.loads(opener.requests[0].data) == {"a": 1} and opener.requests[0].get_method() == "POST"


def test_an_empty_answer_is_none():
    assert Client("secret", Opener(lambda request: Response(b""))).rest("DELETE", "/x") is None


def test_a_refused_request_is_an_error_with_the_status():
    def refuse(request):
        raise urllib.error.HTTPError(request.full_url, 403, "Forbidden", {}, io.BytesIO(b"nope"))

    with pytest.raises(RuntimeError, match="403 nope"):
        Client("secret", Opener(refuse)).rest("GET", "/x")


def test_every_page_is_read_until_a_short_one():
    pages = {1: [1] * 100, 2: [2] * 5}
    opener = Opener(lambda request: Response(json.dumps(pages[int(request.full_url.rsplit("=", 1)[1])]).encode()))
    assert len(Client("secret", opener).list_all("/x?state=open")) == 105
    assert "state=open&per_page=100&page=1" in opener.requests[0].full_url
