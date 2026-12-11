# Key-Value Store

A persistent JSON-valued key-value database with an append-only write-ahead log and compaction.

## Features

- Durable `set`, `get`, and `delete` operations
- WAL replay on startup
- Snapshot compaction

## Tech stack

Python 3.10+ standard library.

## Installation

```console
python -m pip install -r requirements.txt
```

## Usage

```console
python main.py set theme '"dark"'
python main.py get theme
python main.py compact
```

The value argument to `set` must be valid JSON (`"text"`, `42`, `true`, or an object). Pass `--file PATH` before the command to select another store.

## How it works

Every mutation is appended and fsynced to a JSON-lines WAL. Startup replays records after loading a snapshot; compaction atomically writes the current snapshot and clears the WAL.

## Project structure

```text
20-key-value-store/
├── main.py
└── tests/
    └── test_store.py
```

## Running the tests

```console
python -m pytest
```

## Possible improvements

- Add checksums and crash recovery for partial records
- Add batch transactions and TCP access

## License (MIT)

See [LICENSE](LICENSE).
