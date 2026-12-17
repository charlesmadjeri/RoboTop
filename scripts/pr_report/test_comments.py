from pr_report.comments import repost_comment
from pr_report.fakes import FakeClient

MARKER = "<!-- m -->"


def comment(id, body, kind="Bot"):
    return {"id": id, "body": body, "user": {"type": kind}}


def repost(pages):
    client = FakeClient({"/issues/4/comments": {"id": 10}}, {"/repos/o/r/issues/4/comments": pages})
    deleted = repost_comment(client, "o/r", "4", MARKER, f"{MARKER} new")
    return deleted, [call for call in client.calls if call[0] == "DELETE"]


def test_the_new_comment_is_posted_with_the_report_body():
    client = FakeClient({"/issues/4/comments": {"id": 10}})
    repost_comment(client, "o/r", "4", MARKER, "body")
    assert client.calls[0] == ("POST", "/repos/o/r/issues/4/comments", {"body": "body"})


def test_older_bot_comments_with_the_marker_are_deleted():
    deleted, calls = repost([comment(3, f"{MARKER} old"), comment(10, f"{MARKER} new")])
    assert deleted == 1 and calls[0][1] == "/repos/o/r/issues/comments/3"


def test_human_comments_and_other_bot_comments_stay():
    deleted, _ = repost([comment(3, f"{MARKER} quoted", "User"), comment(4, "coverage report"), comment(5, None)])
    assert deleted == 0


def test_a_comment_newer_than_the_posted_one_stays():
    deleted, _ = repost([comment(11, f"{MARKER} newer run")])
    assert deleted == 0
