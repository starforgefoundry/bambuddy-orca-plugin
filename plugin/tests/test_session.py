from conftest import TOKEN


def test_the_token_is_only_in_the_key_store(sessions, key_store, tmp_path):
    assert sessions.identity() == ("staff@example.org", "Test Staff")
    assert list(key_store.passwords.values()) == [TOKEN]
    assert TOKEN not in (tmp_path / "orion" / "session.json").read_text()


def test_clear_signs_out(sessions, key_store):
    sessions.clear()
    assert sessions.identity() is None
    assert key_store.passwords == {}
    sessions.clear()


def test_no_token_is_signed_out(sessions, key_store):
    key_store.passwords.clear()
    assert sessions.identity() is None
