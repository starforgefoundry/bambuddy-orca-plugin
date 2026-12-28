"""Client of the Orion plugin API (contract/plugin-api.yaml), on the standard library."""

import json
from collections.abc import Callable, Iterable, Iterator
from http import HTTPStatus
from http.client import HTTPConnection, HTTPException, HTTPResponse, HTTPSConnection
from pathlib import Path
from typing import Any, NamedTuple, cast
from urllib.parse import quote, urlencode, urlsplit

from .contract import (
    Bundle,
    DeviceAuthorization,
    DeviceToken,
    Error,
    Me,
    PricePreview,
    PricePreviewRequest,
    PrinterList,
    ProjectFile,
    PublishPreset,
    PublishResult,
    RequestList,
    Submission,
    SubmissionResult,
    Upload,
)

API_PREFIX = "/api/farm/v1"
TIMEOUT_SECONDS = 30
UPLOAD_TIMEOUT_SECONDS = 600
UPLOAD_CHUNK_BYTES = 256 * 1024
JSON_TYPE = "application/json"
FILE_TYPE = "application/octet-stream"
DEVICE_NAME_MAX_LENGTH = 100

Progress = Callable[[int, int], None]


class OrionError(Exception):
    """Orion refused the call, and nothing changed there."""

    def __init__(self, problem: Error):
        super().__init__(problem.get("detail") or problem["title"])
        self.problem = problem


class OrionUnavailable(Exception):
    """Orion gave no answer, so it is not known if it did the call."""


class NetworkPermissionError(Exception):
    def __init__(self) -> None:
        super().__init__("OrcaSlicer blocked the connection. Allow Orion when OrcaSlicer asks, then try again.")


class FetchedBundle(NamedTuple):
    bundle: Bundle
    etag: str


class OrionClient:
    def __init__(self, url: str, token: str | None = None):
        self._url = urlsplit(url)
        self._token = token

    def start_device_authorization(self, device_name: str) -> DeviceAuthorization:
        return self._post("/device/authorization", {"device_name": device_name[:DEVICE_NAME_MAX_LENGTH]})

    def poll_device_token(self, device_code: str) -> DeviceToken:
        return self._post("/device/token", {"device_code": device_code})

    def revoke_token(self) -> None:
        self._request("DELETE", "/token")

    def me(self) -> Me:
        return self._get("/me")

    def bundle(self, etag: str | None) -> FetchedBundle | None:
        """None when the bundle did not change after `etag`."""
        response, raw = self._request("GET", "/profiles/bundle", headers={"If-None-Match": etag} if etag else {})
        if response.status == HTTPStatus.NOT_MODIFIED:
            return None
        return FetchedBundle(json.loads(raw), response.getheader("ETag", ""))

    def publish(self, preset: PublishPreset) -> PublishResult:
        return self._post("/profiles", preset)

    def printers(self) -> PrinterList:
        return self._get("/printers")

    def requests(self, query: str) -> RequestList:
        return self._get(f"/requests?{urlencode({'query': query})}")

    def upload(self, path: Path, filename: str, on_progress: Progress) -> Upload:
        return self._post_file(f"/uploads?{urlencode({'filename': filename})}", path, on_progress)

    def upload_project_file(self, request_id: str, printer_model: str, name: str, path: Path) -> ProjectFile:
        query = urlencode({"printer_model": printer_model, "name": name})
        return self._post_file(f"/requests/{quote(request_id, safe='')}/project-files?{query}", path)

    def price_preview(self, request: PricePreviewRequest) -> PricePreview:
        return self._post("/price-preview", request)

    def submit(self, submission: Submission) -> SubmissionResult:
        return self._post("/submissions", submission)

    def _get(self, path: str) -> Any:
        return json.loads(self._request("GET", path)[1])

    def _post(self, path: str, payload: Any) -> Any:
        return json.loads(self._request("POST", path, json.dumps(payload).encode(), {"Content-Type": JSON_TYPE})[1])

    def _post_file(self, path: str, file: Path, on_progress: Progress | None = None) -> Any:
        total = file.stat().st_size

        def body() -> Iterator[bytes]:
            sent = 0
            with file.open("rb") as source:
                while chunk := source.read(UPLOAD_CHUNK_BYTES):
                    yield chunk
                    sent += len(chunk)
                    if on_progress:
                        on_progress(sent, total)

        headers = {"Content-Type": FILE_TYPE, "Content-Length": str(total)}
        return json.loads(self._request("POST", path, body(), headers, UPLOAD_TIMEOUT_SECONDS)[1])

    def _request(
        self,
        method: str,
        path: str,
        body: bytes | Iterable[bytes] | None = None,
        headers: dict[str, str] | None = None,
        timeout: int = TIMEOUT_SECONDS,
    ) -> tuple[HTTPResponse, bytes]:
        headers = {"Accept": JSON_TYPE, **(headers or {})}
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        # Not urllib: OrcaSlicer asks the user once per URL for urllib, but once per host for http.client.
        connection_class = HTTPSConnection if self._url.scheme == "https" else HTTPConnection
        connection = connection_class(self._url.netloc, timeout=timeout)
        try:
            try:
                connection.request(method, f"{API_PREFIX}{path}", body=body, headers=headers)
            except (BrokenPipeError, ConnectionResetError):
                # Orion can refuse a large file before its end, and then the reply has the reason.
                pass
            response = connection.getresponse()
            raw = response.read()
        except PermissionError as error:
            raise NetworkPermissionError() from error
        except (HTTPException, OSError) as error:
            raise OrionUnavailable(str(error)) from error
        finally:
            connection.close()
        if response.status >= HTTPStatus.BAD_REQUEST:
            raise _failure(response.status, raw)
        return response, raw


def _failure(status: int, raw: bytes) -> OrionError | OrionUnavailable:
    try:
        problem = json.loads(raw)
    except ValueError:
        problem = None
    if status < HTTPStatus.INTERNAL_SERVER_ERROR and isinstance(problem, dict) and "type" in problem:
        return OrionError(cast(Error, problem))
    return OrionUnavailable(f"HTTP {status}")
