def repost_comment(client, repo: str, pr: str, marker: str, body: str) -> int:
    posted = client.rest("POST", f"/repos/{repo}/issues/{pr}/comments", {"body": body})
    comments = client.list_all(f"/repos/{repo}/issues/{pr}/comments")
    stale = [
        comment
        for comment in comments
        if comment["id"] < posted["id"] and (comment.get("user") or {}).get("type") == "Bot" and marker in (comment.get("body") or "")
    ]
    for comment in stale:
        client.rest("DELETE", f"/repos/{repo}/issues/comments/{comment['id']}")
    return len(stale)
