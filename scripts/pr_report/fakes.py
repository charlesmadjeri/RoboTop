import io


class Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class Opener:
    def __init__(self, behaviour):
        self.behaviour = behaviour
        self.requests = []

    def open(self, request):
        self.requests.append(request)
        return self.behaviour(request)


class FakeClient:
    def __init__(self, routes=None, pages=None):
        self.routes = routes or {}
        self.pages = pages or {}
        self.calls = []

    def rest(self, method, path, body=None):
        self.calls.append((method, path, body))
        for fragment, answer in self.routes.items():
            if fragment in path:
                if isinstance(answer, Exception):
                    raise answer
                return answer(method, path, body) if callable(answer) else answer
        return None

    def list_all(self, path):
        self.calls.append(("LIST", path, None))
        return self.pages.get(path, [])


def job(name, status="completed", conclusion="success"):
    return {"name": name, "status": status, "conclusion": conclusion, "html_url": f"https://example.test/{name}"}


def artifact(id, name, expired=False):
    return {"id": id, "name": name, "expired": expired}
