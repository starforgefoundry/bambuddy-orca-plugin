"""An Orion made from contract/plugin-api.yaml: it checks each request against the contract and sends the examples.

Run it for a test in OrcaSlicer: `uv run python tests/fake_orion.py 8787`
"""

import json
import re
import sys
import threading
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

import yaml
from jsonschema import Draft202012Validator

CONTRACT = yaml.safe_load((Path(__file__).parents[2] / "contract" / "plugin-api.yaml").read_text(encoding="utf-8"))
PREFIX = "/api/farm/v1"
METHODS = ("get", "post", "delete")
JSON_TYPE = "application/json"
PROBLEM_TYPE = "application/problem+json"
FILE_TYPE = "application/octet-stream"
ETAG = '"bundle-1"'
SHUTDOWN_POLL_SECONDS = 0.01


@dataclass
class Call:
    operation: str
    query: dict[str, str]
    headers: Any
    body: Any


@dataclass
class FakeOrion:
    """`replies` overrides the examples: for each operation, a list of (status, body) that is used from the front."""

    token: str = ""
    url: str = ""
    calls: list[Call] = field(default_factory=list)
    replies: dict[str, list[tuple[int, Any]]] = field(default_factory=dict)
    submissions: dict[str, Any] = field(default_factory=dict)

    def of(self, operation: str) -> list[Call]:
        return [call for call in self.calls if call.operation == operation]

    def refuse(self, operation: str, status: int, code: str, **more: Any) -> None:
        self.replies.setdefault(operation, []).append((status, {"type": code, "title": code, "status": status, **more}))


def _operations() -> list[tuple[str, re.Pattern[str], dict[str, Any]]]:
    return [
        (method, re.compile("^" + re.sub(r"\{\w+\}", "[^/]+", path) + "$"), item[method])
        for path, item in CONTRACT["paths"].items()
        for method in METHODS
        if method in item
    ]


OPERATIONS = _operations()


def check(schema: dict[str, Any], value: Any) -> None:
    Draft202012Validator({**schema, "components": CONTRACT["components"]}).validate(value)


def example(operation: dict[str, Any]) -> tuple[int, Any]:
    status, response = next((int(s), r) for s, r in operation["responses"].items() if s.startswith("2"))
    content = response.get("content", {}).get(JSON_TYPE, {})
    if "examples" in content:
        return status, next(iter(content["examples"].values()))["value"]
    return status, content.get("example")


def _handler(orion: FakeOrion) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            pass

        def _serve(self) -> None:
            url = urlsplit(self.path)
            path = url.path.removeprefix(PREFIX)
            operation = next(o for m, p, o in OPERATIONS if m == self.command.lower() and p.match(path))
            query = {name: values[0] for name, values in parse_qs(url.query).items()}
            for parameter in operation.get("parameters", []):
                assert not parameter.get("required") or parameter["in"] != "query" or parameter["name"] in query
            raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            content = operation.get("requestBody", {}).get("content", {})
            if JSON_TYPE in content:
                body = json.loads(raw)
                check(content[JSON_TYPE]["schema"], body)
            else:
                assert not raw or self.headers["Content-Type"] == FILE_TYPE
                body = raw
            orion.calls.append(Call(operation["operationId"], query, self.headers, body))
            status, reply = self._answer(operation, body)
            self._send(status, reply)

        def _answer(self, operation: dict[str, Any], body: Any) -> tuple[int, Any]:
            name = operation["operationId"]
            if operation.get("security") != [] and self.headers["Authorization"] != f"Bearer {orion.token}":
                return 401, {"type": "unauthorized", "title": "Unauthorized", "status": 401}
            if orion.replies.get(name):
                return orion.replies[name].pop(0)
            status, reply = example(operation)
            if name == "pollDeviceToken":
                orion.token = reply["access_token"]
            if name == "revokeToken":
                orion.token = ""
            if name == "getBundle" and self.headers["If-None-Match"] == ETAG:
                return 304, None
            if name == "submitPlates":
                return status, orion.submissions.setdefault(body["submission_id"], reply)
            return status, reply

        def _send(self, status: int, reply: Any) -> None:
            data = b"" if reply is None else json.dumps(reply).encode()
            self.send_response(status)
            self.send_header("Content-Type", PROBLEM_TYPE if status >= 400 else JSON_TYPE)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("ETag", ETAG)
            self.end_headers()
            self.wfile.write(data)

        do_GET = do_POST = do_DELETE = _serve

    return Handler


def serve(orion: FakeOrion, port: int = 0) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", port), _handler(orion))
    orion.url = f"http://127.0.0.1:{server.server_port}"
    threading.Thread(target=server.serve_forever, args=(SHUTDOWN_POLL_SECONDS,), daemon=True).start()
    return server


if __name__ == "__main__":
    fake = FakeOrion()
    serve(fake, int(sys.argv[1]))
    print(fake.url, flush=True)
    shown = 0
    while True:
        threading.Event().wait(0.5)
        for call in fake.calls[shown:]:
            print(call.operation, call.query, len(call.body), flush=True)
        shown = len(fake.calls)
