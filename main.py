"""Persistent JSON key-value store with a write-ahead log."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any


class KVStore:
    """Append-only WAL-backed mapping with snapshot compaction."""

    def __init__(self, path: Path):
        self.path = path
        self.wal_path = path.with_suffix(path.suffix + ".wal")
        self.values: dict[str, Any] = {}
        if self.path.exists():
            loaded = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(loaded, dict):
                raise ValueError("Snapshot must contain a JSON object.")
            self.values = loaded
        if self.wal_path.exists():
            for line_number, line in enumerate(
                self.wal_path.read_text(encoding="utf-8").splitlines(), start=1
            ):
                if not line.strip():
                    continue
                try:
                    operation = json.loads(line)
                    self._apply(operation)
                except (json.JSONDecodeError, KeyError, ValueError, TypeError) as error:
                    raise ValueError(f"Invalid WAL record on line {line_number}.") from error

    def _apply(self, operation: dict[str, Any]) -> None:
        """Apply one decoded WAL operation."""
        key = operation["key"]
        if not isinstance(key, str):
            raise ValueError("WAL key must be a string.")
        if operation["op"] == "set":
            self.values[key] = operation["value"]
        elif operation["op"] == "delete":
            self.values.pop(key, None)
        else:
            raise ValueError("Unknown WAL operation.")

    def _append(self, operation: dict[str, Any]) -> None:
        """Append, flush, and fsync one mutation before applying it."""
        self.wal_path.parent.mkdir(parents=True, exist_ok=True)
        with self.wal_path.open("a", encoding="utf-8") as wal:
            wal.write(json.dumps(operation, separators=(",", ":")) + "\n")
            wal.flush()
            os.fsync(wal.fileno())
        self._apply(operation)

    def set(self, key: str, value: Any) -> None:
        """Persist a JSON-compatible value."""
        self._append({"op": "set", "key": key, "value": value})

    def get(self, key: str) -> Any:
        """Retrieve a value or raise KeyError."""
        return self.values[key]

    def delete(self, key: str) -> None:
        """Persist deletion of a key."""
        if key not in self.values:
            raise KeyError(key)
        self._append({"op": "delete", "key": key})

    def compact(self) -> None:
        """Write a snapshot atomically and truncate the WAL."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        temporary.write_text(json.dumps(self.values, sort_keys=True), encoding="utf-8")
        os.replace(temporary, self.path)
        self.wal_path.write_text("", encoding="utf-8")


def main() -> None:
    """Run the key-value CLI."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path, default=Path("store.json"))
    commands = parser.add_subparsers(dest="command", required=True)
    set_parser = commands.add_parser("set")
    set_parser.add_argument("key")
    set_parser.add_argument("value", help="JSON value")
    get_parser = commands.add_parser("get")
    get_parser.add_argument("key")
    delete_parser = commands.add_parser("delete")
    delete_parser.add_argument("key")
    commands.add_parser("compact")
    args = parser.parse_args()
    try:
        store = KVStore(args.file)
        if args.command == "set":
            store.set(args.key, json.loads(args.value))
        elif args.command == "get":
            print(json.dumps(store.get(args.key)))
        elif args.command == "delete":
            store.delete(args.key)
        else:
            store.compact()
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
