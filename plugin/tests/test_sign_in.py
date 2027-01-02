import threading

import pytest

from orion.client import OrionClient, OrionError
from orion.sign_in import SignInCanceled, sign_in


class Clock:
    """A stop event that is never set and keeps the waits."""

    def __init__(self):
        self.waits = []

    def wait(self, seconds):
        self.waits.append(seconds)
        return False


@pytest.fixture
def client(orion):
    return OrionClient(orion.url)


def test_asks_until_the_staff_member_approves(client, orion):
    orion.refuse("pollDeviceToken", 400, "authorization_pending")
    orion.refuse("pollDeviceToken", 400, "slow_down")
    orion.replies["pollDeviceToken"].append((502, "Bad gateway"))
    clock, codes = Clock(), []
    token = sign_in(client, "Laptop 3", codes.append, clock)
    assert token["name"] == "Test Staff"
    assert [code["user_code"] for code in codes] == ["WDJB-MJHT"]
    assert clock.waits == [5, 5, 10, 10]
    assert orion.of("startDeviceAuthorization")[0].body == {"device_name": "Laptop 3"}


@pytest.mark.parametrize("code", ["access_denied", "expired_token"])
def test_a_refused_sign_in_stops(client, orion, code):
    orion.refuse("pollDeviceToken", 400, code)
    with pytest.raises(OrionError) as error:
        sign_in(client, "Laptop 3", lambda code: None, Clock())
    assert error.value.problem["type"] == code


def test_a_closed_window_stops_the_sign_in(client, orion):
    stop = threading.Event()
    stop.set()
    with pytest.raises(SignInCanceled):
        sign_in(client, "Laptop 3", lambda code: None, stop)
    assert orion.of("pollDeviceToken") == []
