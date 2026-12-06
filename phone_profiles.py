"""Conservative Cisco ringtone profiles and local file validation (v1.3.0).

No network access, file writes, or phone configuration changes. Profile rules
represent documented formats, not guarantees of device/firmware compatibility.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PhoneProfile:
    key: str
    label: str
    recommended_format: str | None
    description: str
    reference_url: str | None = None


PROFILES = (
    PhoneProfile(
        "manual", "Manual / Unknown phone model", None,
        "Choose RAW or RWB manually. Phone compatibility has not been verified."
    ),
    PhoneProfile(
        "legacy_cucm_raw", "Legacy Cisco Unified IP Phone (CUCM RAW)", "RAW",
        "Documented legacy CUCM raw ringtone: 8 kHz, mono, 8-bit G.711 mu-law, "
        "240-16,080 samples in multiples of 240. Exact model and firmware matter.",
        "https://www.cisco.com/en/US/docs/voice_ip_comm/cucm/admin/3_1_2/ccmsys/a07rings.html",
    ),
    PhoneProfile(
        "8800_cucm_wideband", "Cisco 8800 Series (CUCM wideband)", "RWB",
        "Cisco documents Ringlist-wb.xml for the 8800 Series with CUCM. "
        "Confirm the particular phone, firmware, and provisioning method.",
        "https://www.cisco.com/c/en/us/td/docs/voice_ip_comm/cuipph/8800-series/english/adminguide/P881_BK_C136782F_00_cisco-ip-phone-8800_series/P881_BK_C136782F_00_cisco-ip-phone-8811-8841_chapter_01010.html",
    ),
)

PROFILE_BY_KEY = {p.key: p for p in PROFILES}


@dataclass(frozen=True)
class ValidationResult:
    status: str  # 'compatible_format', 'warning', 'unverified'
    messages: tuple[str, ...]
    samples: int | None = None
    duration_seconds: float | None = None


def get_profile(key: str) -> PhoneProfile:
    try:
        return PROFILE_BY_KEY[key]
    except KeyError as exc:
        raise ValueError(f"Unknown Cisco phone profile: {key}") from exc


def validate_file(filename: str | Path, profile_key: str = "manual") -> ValidationResult:
    """Check file *shape* for a profile, without modifying it.

    Headerless RAW/RWB format cannot be cryptographically distinguished from
    arbitrary bytes: passing validation does not prove encoding or playback.
    """
    profile = get_profile(profile_key)
    file = Path(filename)
    if not file.is_file():
        return ValidationResult("warning", ("Audio file does not exist.",))
    suffix = file.suffix.lower()
    if suffix not in (".raw", ".rwb"):
        return ValidationResult("warning", ("Only RAW and RWB output files can be validated.",))

    size = file.stat().st_size
    if size == 0:
        return ValidationResult("warning", ("Audio file is empty.",))
    sample_bytes, rate = (1, 8000) if suffix == ".raw" else (2, 16000)
    if size % sample_bytes:
        return ValidationResult("warning", ("File contains an incomplete audio sample.",))
    samples = size // sample_bytes
    duration = samples / rate
    messages: list[str] = []

    if suffix == ".raw" and samples % 240:
        messages.append("RAW sample count must be divisible by 240 for the documented legacy profile.")
    if suffix == ".rwb" and samples % 240:
        messages.append("RWB sample count is not a multiple of 240 (converter output normally is).")

    if profile.key == "legacy_cucm_raw":
        if suffix != ".raw":
            messages.append("This profile requires a .raw file, not .rwb.")
        if not 240 <= samples <= 16080:
            messages.append("Legacy RAW requires 240 to 16,080 samples (about 0.03–2.01 seconds).")
        if messages:
            return ValidationResult("warning", tuple(messages), samples, duration)
        return ValidationResult("compatible_format", (
            "File size and sample count match legacy RAW requirements. "
            "Headerless bytes cannot establish codec authenticity or actual phone compatibility.",
        ), samples, duration)

    if profile.key == "8800_cucm_wideband":
        if suffix != ".rwb":
            messages.append("This profile recommends .rwb and Ringlist-wb.xml; RAW support varies by model.")
        if messages:
            return ValidationResult("warning", tuple(messages), samples, duration)
        return ValidationResult("unverified", (
            "RWB size is structurally plausible, but file bytes alone cannot verify 16 kHz "
            "signed PCM encoding or compatibility with a specific 8800 phone and firmware.",
        ), samples, duration)

    return ValidationResult("warning" if messages else "unverified",
                            tuple(messages) if messages else (
                                "No specific phone profile selected; actual compatibility is unverified.",
                            ), samples, duration)


def validate_planned_duration(output_format: str, duration_seconds: float | None,
                              profile_key: str = "manual") -> ValidationResult:
    """Give advisory duration checks before conversion; final file needs validation.

    None means 'full' and final duration is unknown in advance.
    """
    profile = get_profile(profile_key)
    fmt = output_format.upper()
    if fmt not in ("RAW", "RWB"):
        raise ValueError("Output format must be RAW or RWB.")
    if duration_seconds is not None and (duration_seconds <= 0 or duration_seconds != duration_seconds):
        return ValidationResult("warning", ("Duration must be a positive number.",))
    if profile.key == "legacy_cucm_raw":
        if fmt != "RAW":
            return ValidationResult("warning", ("Legacy CUCM RAW profile requires RAW output.",))
        if duration_seconds is None:
            return ValidationResult("unverified", ("Full duration selected; check the finished RAW file is at most 16,080 samples.",))
        if duration_seconds > 16080 / 8000:
            return ValidationResult("warning", (
                "Selected duration exceeds the documented legacy RAW limit of 2.01 seconds.",
            ))
        return ValidationResult("unverified", (
            "Selected duration is within the legacy RAW limit; validate the finished file after conversion.",
        ))
    if profile.key == "8800_cucm_wideband" and fmt != "RWB":
        return ValidationResult("warning", ("This profile recommends RWB output; phone-specific RAW support is unverified.",))
    return ValidationResult("unverified", (
        "A specific model/firmware playback result cannot be determined from duration alone.",
    ))
