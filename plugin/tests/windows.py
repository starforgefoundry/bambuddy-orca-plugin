"""A window like that of OrcaSlicer, with a page that calls the plugin and waits for the reply."""

import itertools
import threading

REPLY_SECONDS = 5
TEARDOWN_SECONDS = 0.05


class FakeWindow:
    def __init__(self, boot, on_message, on_close):
        self.boot = boot
        self.posts = []
        self._on_message = on_message
        self._on_close = on_close
        self._ids = itertools.count()
        self._posted = threading.Condition()
        self._destroyed = threading.Event()

    def post(self, data):
        with self._posted:
            self.posts.append(data)
            self._posted.notify_all()

    def close(self):
        self._on_close()
        threading.Timer(TEARDOWN_SECONDS, self._destroyed.set).start()

    def is_open(self):
        return not self._destroyed.is_set()

    def events(self, kind):
        return [post for post in self.posts if post["type"] == kind]

    def call(self, name, /, **args):
        call_id = next(self._ids)
        self._on_message({"id": call_id, "call": name, "args": args})

        def reply():
            return next((post for post in self.events("reply") if post["id"] == call_id), None)

        with self._posted:
            assert self._posted.wait_for(reply, REPLY_SECONDS), f"no reply to {name}"
        return {key: value for key, value in reply().items() if key in ("result", "error")}
