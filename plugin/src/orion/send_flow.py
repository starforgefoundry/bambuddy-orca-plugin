"""The send window of one print job. `run` returns when the plates are in Orion or the window is closed."""

import time
import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, TypedDict

from .bundle import BundleStore
from .flow import Call, Flow, OpenWindow
from .plate import LocalPlate, local_plates
from .session import SessionStore

RESULT_OK = 0
RESULT_CANCELED = -18
POLL_SECONDS = 0.2


@dataclass(frozen=True)
class SendJob:
    sliced_file: Path
    project_name: str
    project_dir: Path
    export_project: Callable[[Path], None]


class JobPlates(TypedDict):
    job_id: str
    project_name: str
    plates: list[LocalPlate]


@dataclass(frozen=True)
class Notice:
    """The toast after a send."""

    text: str
    link_text: str
    link_url: str


class UploadStopped(Exception):
    pass


class SendFlow(Flow):
    page = "/orca/send"

    def __init__(self, sessions: SessionStore, bundles: BundleStore, open_window: OpenWindow, job: SendJob):
        super().__init__(sessions, bundles, open_window)
        self._job = job
        self._job_id = str(uuid.uuid4())
        self._project_file = job.project_dir / f"{self._job_id}.3mf"
        self._files = {"sliced": job.sliced_file, "project": self._project_file}
        self._upload_percent = 0
        self.notice: Notice | None = None

    def worker_calls(self) -> Mapping[str, Call]:
        return {**super().worker_calls(), "plates": self._plates, "upload": self._upload}

    def ui_calls(self) -> Mapping[str, Call]:
        # OrcaSlicer reports a close on the same thread, so a close cannot come before a finish that was sent first.
        return {"exportProject": self._export_project, "finish": self._finish}

    def run(self, is_canceled: Callable[[], bool], on_progress: Callable[[int], None]) -> int:
        """`on_progress` is called from this thread, the one that OrcaSlicer's progress callback must use."""
        window = self.open()
        reported = 0
        while not self.closed.wait(POLL_SECONDS):
            if is_canceled():
                self.closed.set()
            elif self._upload_percent != reported:
                reported = self._upload_percent
                on_progress(reported)
        window.close()
        # OrcaSlicer closes its print dialog after this returns, and cannot while this window is on top of it.
        while window.is_open():
            time.sleep(POLL_SECONDS)
        self._project_file.unlink(missing_ok=True)
        return RESULT_OK if self.notice else RESULT_CANCELED

    def _plates(self, args: dict[str, Any]) -> JobPlates:
        return {
            "job_id": self._job_id,
            "project_name": self._job.project_name,
            "plates": local_plates(self._job.sliced_file),
        }

    def _export_project(self, args: dict[str, Any]) -> None:
        self._project_file.parent.mkdir(parents=True, exist_ok=True)
        self._job.export_project(self._project_file)

    def _upload(self, args: dict[str, Any]) -> Any:
        self._upload_percent = 0
        file = args["file"]

        def report(sent: int, total: int) -> None:
            if self.closed.is_set():
                raise UploadStopped()
            percent = sent * 100 // total
            if percent != self._upload_percent:
                self._upload_percent = percent
                self.post({"type": "upload-progress", "file": file, "percent": percent})

        return self._sessions.client().upload(args["path"], args["query"], self._files[file], report)

    def _finish(self, args: dict[str, Any]) -> None:
        self.notice = Notice(args["text"], args["link_text"], self.orion_url(args["link_url"]))
        self.closed.set()
