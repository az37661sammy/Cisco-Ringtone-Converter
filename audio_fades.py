"""Validation and FFmpeg filter construction for optional ringtone fades.

This module does not modify source audio or write files. The caller must pass
its filter output to FFmpeg when rendering a preview or converted ringtone.
"""
from __future__ import annotations

import math


def validate_fades(fade_in: float = 0.0, fade_out: float = 0.0,
                   duration: float | None = None) -> tuple[float, float]:
    """Validate fade lengths; require a known positive clip duration for active fades.

    Fades cannot exceed the selected clip's duration, and combined fade lengths
    cannot exceed the duration (avoids unexpected overlapping ramps).
    """
    values = []
    for name, raw in (("Fade in", fade_in), ("Fade out", fade_out)):
        try:
            seconds = float(raw)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{name} must be a number of seconds.") from exc
        if not math.isfinite(seconds) or seconds < 0:
            raise ValueError(f"{name} must be a finite, non-negative number.")
        values.append(seconds)

    in_seconds, out_seconds = values
    if in_seconds or out_seconds:
        if duration is None:
            raise ValueError("Choose a finite clip duration before applying fades.")
        try:
            clip_seconds = float(duration)
        except (TypeError, ValueError) as exc:
            raise ValueError("Clip duration must be a number.") from exc
        if not math.isfinite(clip_seconds) or clip_seconds <= 0:
            raise ValueError("Clip duration must be finite and positive.")
        if in_seconds + out_seconds > clip_seconds + 1e-9:
            raise ValueError("Combined Fade In and Fade Out cannot exceed clip duration.")
    return in_seconds, out_seconds


def build_audio_filter(volume: float, fade_in: float = 0.0,
                       fade_out: float = 0.0, duration: float | None = None) -> str:
    """Return one -af filter expression for volume and clip-relative fades.

    The upstream FFmpeg command must seek/trim before this filter. Duration is
    the selected clip's playback length (not the source file's total length).
    """
    try:
        level = float(volume)
    except (TypeError, ValueError) as exc:
        raise ValueError("Volume must be a number.") from exc
    if not math.isfinite(level) or not 0 <= level <= 200:
        raise ValueError("Volume must be between 0 and 200 percent.")
    fi, fo = validate_fades(fade_in, fade_out, duration)
    filters = [f"volume={level / 100:g}"]
    if fi:
        filters.append(f"afade=t=in:st=0:d={fi:.6f}")
    if fo:
        filters.append(f"afade=t=out:st={max(0.0, float(duration) - fo):.6f}:d={fo:.6f}")
    return ",".join(filters)
