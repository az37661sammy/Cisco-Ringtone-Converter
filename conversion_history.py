"""Local-only conversion history for Cisco Ringtone Converter.

Standard-library implementation; no network connections or telemetry.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

APP_FOLDER = "CiscoRingtoneConverter"
HISTORY_FILENAME = "conversion_history.json"
MAX_ENTRIES = 500


def history_path() -> Path:
    """Return a writable per-user app-data path, on Windows/macOS/Linux."""
    home = Path.home()
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or (home / "AppData" / "Local"))
    elif sys.platform == "darwin":
        base = home / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_STATE_HOME") or (home / ".local" / "state"))
    return base / APP_FOLDER / HISTORY_FILENAME


def load_history() -> list[dict]:
    """Read saved history. Missing/invalid files are treated as empty."""
    path = history_path()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return []
    if not isinstance(data, list):
        return []
    return [entry for entry in data if isinstance(entry, dict)][:MAX_ENTRIES]


def _save_history(entries: list[dict]) -> None:
    """Write atomically to avoid corrupting history on interruption."""
    path = history_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent,
            prefix=".conversion_history_", suffix=".tmp", delete=False,
        ) as stream:
            temporary = Path(stream.name)
            json.dump(entries[:MAX_ENTRIES], stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def record_success(input_file: str, output_file: str, output_format: str,
                   *, duration: float | None = None, size: int | None = None) -> dict:
    """Add a successful conversion; does not copy or modify audio files."""
    fmt = output_format.upper()
    if fmt not in {"RAW", "RWB"}:
        raise ValueError("Output format must be RAW or RWB")
    source = Path(input_file).expanduser().resolve(strict=False)
    output = Path(output_file).expanduser().resolve(strict=False)
    entry = {
        "converted_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source_file": str(source),
        "source_format": source.suffix.lower().lstrip("."),
        "output_file": str(output),
        "output_format": fmt,
        "status": "success",
    }
    if duration is not None:
        entry["duration_seconds"] = round(float(duration), 3)
    if size is not None:
        entry["size_bytes"] = int(size)
    entries = load_history()
    entries.insert(0, entry)
    _save_history(entries)
    return entry


def remove_entry(index: int) -> None:
    """Remove a history record without deleting the underlying audio file."""
    entries = load_history()
    del entries[index]
    _save_history(entries)


def remove_entries(indices: list[int]) -> None:
    """Remove selected history records in one write; never delete audio files."""
    entries = load_history()
    unique = set(indices)
    if not all(isinstance(index, int) and not isinstance(index, bool)
               and 0 <= index < len(entries) for index in unique):
        raise IndexError("Invalid history selection")
    _save_history([entry for index, entry in enumerate(entries) if index not in unique])


def clear_history() -> None:
    """Clear records without deleting converted audio files."""
    _save_history([])
