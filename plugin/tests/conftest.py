import keyring
import pytest
from fake_orion import FakeOrion, serve
from keyring.backend import KeyringBackend
from keyring.errors import PasswordDeleteError

from orion.bundle import BundleStore
from orion.session import SessionStore

TOKEN = "test-token"


class MemoryKeyring(KeyringBackend):
    priority = 1

    def __init__(self):
        self.passwords = {}

    def get_password(self, service, username):
        return self.passwords.get((service, username))

    def set_password(self, service, username, password):
        self.passwords[service, username] = password

    def delete_password(self, service, username):
        if self.passwords.pop((service, username), None) is None:
            raise PasswordDeleteError()


@pytest.fixture(autouse=True)
def key_store():
    before = keyring.get_keyring()
    backend = MemoryKeyring()
    keyring.set_keyring(backend)
    yield backend
    keyring.set_keyring(before)


@pytest.fixture
def orion():
    fake = FakeOrion(token=TOKEN)
    server = serve(fake)
    yield fake
    server.shutdown()


@pytest.fixture
def signed_out(orion, tmp_path):
    return SessionStore(tmp_path / "orion" / "session.json", orion.url)


@pytest.fixture
def sessions(signed_out):
    signed_out.save({"access_token": TOKEN, "token_type": "Bearer", "email": "staff@example.org", "name": "Test Staff"})
    return signed_out


@pytest.fixture
def reloaded():
    return []


@pytest.fixture
def bundles(tmp_path, reloaded):
    return BundleStore(tmp_path, tmp_path / "orion" / "bundle.json", "orion.example.org", reloaded.append)
