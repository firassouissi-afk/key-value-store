"""Tests for WAL durability and snapshot compaction."""

from main import KVStore


def test_wal_replay_and_compaction(tmp_path):
    """Mutations survive reopening and remain after compaction."""
    path = tmp_path / "store.json"
    store = KVStore(path)
    store.set("answer", 42)
    store.set("name", "Ada")
    reopened = KVStore(path)
    assert reopened.get("answer") == 42
    reopened.compact()
    assert KVStore(path).get("name") == "Ada"


def test_delete_is_persisted(tmp_path):
    """Deleted keys stay absent after a restart."""
    path = tmp_path / "store.json"
    store = KVStore(path)
    store.set("x", 1)
    store.delete("x")
    assert "x" not in KVStore(path).values
