"""Local ringtone library for Cisco Ringtone Converter v1.3.0.

References existing RAW/RWB files; never copies, moves, or deletes audio.
No network activity or telemetry. Uses only Python's standard library.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

APP_FOLDER = "CiscoRingtoneConverter"
LIBRARY_FILENAME = "ringtone_library.json"
MAX_ENTRIES = 1000
SUPPORTED_EXTENSIONS = {".raw", ".rwb"}


def library_path() -> Path:
    home = Path.home()
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or home / "AppData" / "Local")
    elif sys.platform == "darwin":
        base = home / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_STATE_HOME") or home / ".local" / "state")
    return base / APP_FOLDER / LIBRARY_FILENAME


def load_library() -> list[dict]:
    """Read saved library references; malformed data is ignored."""
    try:
        data = json.loads(library_path().read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return []
    if not isinstance(data, list):
        return []
    return [item for item in data if isinstance(item, dict) and isinstance(item.get("path"), str)][:MAX_ENTRIES]


def _save_library(items: list[dict]) -> None:
    dest = library_path()
    dest.parent.mkdir(parents=True, exist_ok=True)
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=dest.parent,
            prefix=".ringtone_library_", suffix=".tmp", delete=False,
        ) as handle:
            temp_path = Path(handle.name)
            json.dump(items[:MAX_ENTRIES], handle, indent=2, ensure_ascii=False)
            handle.write("\n")
        os.replace(temp_path, dest)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def add_ringtone(filename: str | Path) -> dict:
    """Add an existing ringtone by reference. Reject duplicates and invalid files."""
    path = Path(filename).expanduser().resolve(strict=True)
    if not path.is_file():
        raise ValueError("Not a regular file")
    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError("Ringtone Library accepts only .raw and .rwb files")
    items = load_library()
    normalized = os.path.normcase(str(path))
    if any(os.path.normcase(str(Path(item["path"]))) == normalized for item in items):
        raise ValueError("This ringtone is already in the library")
    if len(items) >= MAX_ENTRIES:
        raise ValueError(f"Library limit reached ({MAX_ENTRIES} entries)")
    item = {
        "path": str(path),
        "name": path.name,
        "format": path.suffix[1:].upper(),
        "added_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "size_bytes": path.stat().st_size,
    }
    items.insert(0, item)
    _save_library(items)
    return item


def remove_ringtone(index: int) -> None:
    """Remove a library record, never an audio file."""
    items = load_library()
    if not isinstance(index, int) or index < 0 or index >= len(items):
        raise IndexError("No library entry at this index")
    del items[index]
    _save_library(items)


def clear_library() -> None:
    """Clear saved references without affecting audio files."""
    _save_library([])


def ringtone_exists(item: dict) -> bool:
    path = item.get("path")
    return isinstance(path, str) and Path(path).is_file()
