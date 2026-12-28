"""The device sign-in (RFC 8628): the staff member approves in the system browser while the plugin asks for the token."""

import threading
import time
from collections.abc import Callable

from .client import OrionClient, OrionError, OrionUnavailable
from .contract import DeviceAuthorization, DeviceToken

PENDING = "authorization_pending"
SLOW_DOWN = "slow_down"
SLOW_DOWN_SECONDS = 5


class SignInCanceled(Exception):
    pass


def sign_in(
    client: OrionClient,
    device_name: str,
    on_code: Callable[[DeviceAuthorization], None],
    stop: threading.Event,
) -> DeviceToken:
    authorization = client.start_device_authorization(device_name)
    on_code(authorization)
    interval = authorization["interval"]
    deadline = time.monotonic() + authorization["expires_in"]
    while not stop.wait(interval):
        try:
            return client.poll_device_token(authorization["device_code"])
        except OrionUnavailable:
            if time.monotonic() > deadline:
                raise
        except OrionError as error:
            if error.problem["type"] == SLOW_DOWN:
                interval += SLOW_DOWN_SECONDS
            elif error.problem["type"] != PENDING:
                raise
    raise SignInCanceled()
