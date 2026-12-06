"""Create Cisco ringtone ZIP packages from existing RAW and RWB files.

Local-only, standard-library export. Reuses the existing Ringlist XML builder
and validator. Does not change the supplied ringtone files.
"""
from __future__ import annotations

import os
import tempfile
import zipfile
from pathlib import Path
from typing import Iterable

from ringlist_generator import MAX_NAME, MAX_RINGS, build_xml, validate_xml


class PackageExportError(ValueError):
    """A package cannot be created from the selected files."""


def export_ringtone_zip(files: Iterable[str | Path], destination: str | Path) -> dict:
    """Export selected .raw/.rwb files and format-specific Ringlist XML files.

    Args:
        files: Existing ringtone paths. Display names come from file stems.
        destination: A new .zip path; existing ZIPs are never overwritten.

    Returns:
        Dict containing the ZIP path, ringtone count, and included filenames.

    Rules:
        Up to 50 files per format, no duplicate archive names (case-insensitive),
        and no files larger than the ZIP format's standard size limits.
        Source files are read, never modified, moved, or deleted.
    """
    sources = [Path(item).expanduser().absolute() for item in files]
    if not sources:
        raise PackageExportError("Select at least one RAW or RWB ringtone.")
    destination = Path(destination).expanduser().absolute()
    if destination.suffix.lower() != ".zip":
        raise PackageExportError("The output filename must end in .zip.")
    if destination.exists():
        raise FileExistsError(f"The ZIP already exists: {destination}")

    group: dict[str, list[tuple[str, str]]] = {"RAW": [], "RWB": []}
    seen: set[str] = set()
    for source in sources:
        if source.is_symlink() or not source.is_file():
            raise PackageExportError(f"Ringtone is missing or is not a regular file: {source}")
        fmt = source.suffix.upper().lstrip(".")
        if fmt not in group:
            raise PackageExportError(f"Only .raw and .rwb ringtones are supported: {source.name}")
        if not source.name or len(source.name) > MAX_NAME:
            raise PackageExportError(
                f"Filename must be {MAX_NAME} characters or fewer for Cisco Ringlist XML: {source.name}"
            )
        if not source.stem or len(source.stem) > MAX_NAME:
            raise PackageExportError(f"Invalid ringtone display name: {source.name}")
        if source.stat().st_size == 0:
            raise PackageExportError(f"Ringtone file is empty: {source.name}")
        key = source.name.casefold()
        if key in seen or key in {"ringlist.xml", "ringlist-wb.xml"}:
            raise PackageExportError(f"Duplicate/conflicting filename in ZIP: {source.name}")
        seen.add(key)
        group[fmt].append((source.stem, source.name))
        if len(group[fmt]) > MAX_RINGS:
            raise PackageExportError(f"No more than {MAX_RINGS} {fmt} ringtones per ZIP.")

    xml_files: dict[str, bytes] = {}
    for fmt, xml_name in (("RAW", "Ringlist.xml"), ("RWB", "Ringlist-wb.xml")):
        if group[fmt]:
            xml_text = build_xml(group[fmt], fmt)
            validate_xml(xml_text, fmt)
            xml_files[xml_name] = xml_text.encode("utf-8")

    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            prefix=".cisco-ringtones-", suffix=".zip.tmp",
            dir=destination.parent, delete=False,
        ) as temp:
            temporary = Path(temp.name)
        with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED, allowZip64=True) as archive:
            for source in sources:
                archive.write(source, arcname=source.name)
            for xml_name, xml_data in xml_files.items():
                archive.writestr(xml_name, xml_data)
        # Reserve destination atomically. Never overwrite an existing archive.
        fd = os.open(destination, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        try:
            with os.fdopen(fd, "wb") as output, temporary.open("rb") as input_file:
                import shutil
                shutil.copyfileobj(input_file, output)
        except BaseException:
            destination.unlink(missing_ok=True)
            raise
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)

    return {"path": str(destination), "ringtones": len(sources),
            "included": [p.name for p in sources] + list(xml_files)}
