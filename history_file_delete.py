"""Validate and permanently delete converted RAW/RWB history output files only.

No network, no source-file deletion; history records are left intact.
"""
from __future__ import annotations

import os
import stat
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Target:
    path: Path
    identity: tuple[int, int, int, int]


def _key(path: str | Path) -> str:
    return os.path.normcase(os.path.realpath(os.path.abspath(os.fspath(path))))


def prepare_deletions(selected: list[dict], all_entries: list[dict]) -> list[Target]:
    """Prepare verified targets or fail closed without touching any files."""
    protected_sources = {
        _key(src) for entry in all_entries
        if isinstance(entry, dict)
        for src in [entry.get("source_file")]
        if isinstance(src, str) and src.strip()
    }
    result = []
    seen = set()
    for entry in selected:
        fmt = entry.get("output_format")
        raw = entry.get("output_file")
        if fmt not in ("RAW", "RWB") or not isinstance(raw, str) or not raw.strip():
            raise ValueError("Deletion blocked: invalid converted output in history.")
        path = Path(raw)
        if not path.is_absolute() or path.suffix.lower() != "." + fmt.lower():
            raise ValueError(f"Deletion blocked: output path or extension does not match {fmt}: {path}")
        if path.is_symlink() or not path.exists():
            raise ValueError(f"Deletion blocked: missing or symbolic-link output: {path}")
        key = _key(path)
        if key in protected_sources:
            raise ValueError(f"Deletion blocked: output is also an original source recording: {path}")
        if key in seen:
            continue
        st = path.stat()
        if not stat.S_ISREG(st.st_mode):
            raise ValueError(f"Deletion blocked: not a regular audio file: {path}")
        size = entry.get("size_bytes")
        if size is not None and (type(size) is not int or st.st_size != size):
            raise ValueError(f"Deletion blocked: file size differs from conversion history: {path}")
        seen.add(key)
        result.append(Target(path, (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns)))
    return result


def delete_prepared_files(targets: list[Target]) -> tuple[list[Path], list[str]]:
    """Recheck identity just before unlink; never remove history or input files."""
    deleted = []
    errors = []
    for target in targets:
        try:
            if target.path.is_symlink():
                raise ValueError("File became a symlink")
            st = target.path.stat()
            if not stat.S_ISREG(st.st_mode) or (
                st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns
            ) != target.identity:
                raise ValueError("File changed since confirmation")
            target.path.unlink()
            deleted.append(target.path)
        except (OSError, ValueError) as exc:
            errors.append(f"{target.path}: {exc}")
    return deleted, errors
