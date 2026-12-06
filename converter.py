import subprocess
import math
from pathlib import Path
import os
import sys
import shutil
from audio_fades import build_audio_filter

def get_ffmpeg_exe():
    """Locate FFmpeg on Windows, macOS, or Linux."""
    name = "ffmpeg.exe" if sys.platform == "win32" else "ffmpeg"

    override = os.environ.get("CISCO_FFMPEG_PATH")
    if override:
        candidate = Path(override).expanduser()
        if candidate.is_file():
            return str(candidate.resolve())
        raise FileNotFoundError("Custom FFmpeg executable not found.")

    locations = []

    if getattr(sys, "frozen", False):
        locations.append(Path(sys.executable).resolve().parent)
        locations.append(Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)))

    locations.append(Path(__file__).resolve().parent)

    for base in locations:
        for candidate in (base / "bin" / name, base / name):
            if candidate.is_file():
                return str(candidate)

    installed = shutil.which("ffmpeg")
    if installed:
        return installed

    raise FileNotFoundError(
        "FFmpeg executable not found. Install FFmpeg or set CISCO_FFMPEG_PATH."
    )

SAMPLE_RATE = 8000
MIN_SAMPLES = 240
MAX_SAMPLES = 16080
SAMPLE_BLOCK = 240

SUPPORTED_FORMATS = (
    ".mp3", ".wav", ".flac", ".m4a",
    ".ogg", ".aac", ".wma"
)

def convert_to_raw(
    input_file,
    output_file,
    start_time=0.0,
    duration=30.0,
    volume=100,
    fade_in=0.0,
    fade_out=0.0
):
    source = Path(input_file)
    destination = Path(output_file)

    if not source.is_file():
        raise FileNotFoundError("Input audio file not found.")

    if source.suffix.lower() not in SUPPORTED_FORMATS:
        raise ValueError("Unsupported audio format.")

    if destination.suffix.lower() != ".raw":
        raise ValueError("Output must have a .raw extension.")

    if not start_time >= 0:
        raise ValueError("Invalid start time.")

    if duration is not None and (not math.isfinite(duration) or duration < 0.03):
        raise ValueError("Duration must be at least 0.03 seconds.")

    if not 0 <= volume <= 200:
        raise ValueError("Volume must be between 0 and 200 percent.")

    ffmpeg = get_ffmpeg_exe()

    command = [
        ffmpeg,
        "-hide_banner",
        "-loglevel", "error",
        "-nostdin",
        "-ss", str(start_time),
        "-i", str(source),
        *([] if duration is None else ["-t", str(duration)]),
        "-vn",
        "-ac", "1",
        "-ar", str(SAMPLE_RATE),
        "-af", build_audio_filter(volume, fade_in, fade_out, duration),
        "-c:a", "pcm_mulaw",
        "-f", "mulaw",
        "pipe:1"
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        creationflags=getattr(
            subprocess, "CREATE_NO_WINDOW", 0
        )
    )

    if result.returncode != 0:
        raise RuntimeError(
            result.stderr.decode(errors="replace")
        )

    audio = result.stdout

    if not audio:
        raise ValueError("No audio found in the selected range.")

    padding = (-len(audio)) % SAMPLE_BLOCK
    audio += b"\xff" * padding

    if len(audio) < MIN_SAMPLES:
        audio += b"\xff" * (MIN_SAMPLES - len(audio))

    audio = b"\xff" + audio[1:-1] + b"\xff"

    destination.write_bytes(audio)

    return {
        "filename": destination.name,
        "samples": len(audio),
        "duration": len(audio) / SAMPLE_RATE,
        "sample_rate": SAMPLE_RATE,
        "encoding": "G.711 mu-law",
        "channels": 1,
        "size": len(audio)
    }

def convert_to_rwb(
    input_file,
    output_file,
    start_time=0.0,
    duration=30.0,
    volume=100,
    fade_in=0.0,
    fade_out=0.0
):
    source = Path(input_file)
    destination = Path(output_file)

    if not source.is_file():
        raise FileNotFoundError("Input audio file not found.")

    if source.suffix.lower() not in SUPPORTED_FORMATS:
        raise ValueError("Unsupported audio format.")

    if destination.suffix.lower() != ".rwb":
        raise ValueError("Output must have a .rwb extension.")

    if not start_time >= 0:
        raise ValueError("Invalid start time.")

    if duration is not None and (not math.isfinite(duration) or duration < 0.015):
        raise ValueError("Duration must be at least 0.015 seconds.")

    if not 0 <= volume <= 200:
        raise ValueError("Volume must be between 0 and 200 percent.")

    command = [
        get_ffmpeg_exe(),
        "-hide_banner",
        "-loglevel", "error",
        "-nostdin",
        "-ss", str(start_time),
        "-i", str(source),
        *([] if duration is None else ["-t", str(duration)]),
        "-vn",
        "-ac", "1",
        "-ar", "16000",
        "-af", build_audio_filter(volume, fade_in, fade_out, duration),
        "-c:a", "pcm_s16le",
        "-f", "s16le",
        "pipe:1"
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        creationflags=getattr(
            subprocess, "CREATE_NO_WINDOW", 0
        )
    )

    if result.returncode != 0:
        raise RuntimeError(
            result.stderr.decode(errors="replace")
        )

    audio = result.stdout

    if not audio:
        raise ValueError("No audio found in the selected range.")

    samples = len(audio) // 2
    padding = (-samples) % 240
    audio += b"\x00\x00" * padding

    audio = b"\x00\x00" + audio[2:-2] + b"\x00\x00"

    destination.write_bytes(audio)

    return {
        "filename": destination.name,
        "samples": len(audio) // 2,
        "duration": len(audio) / 32000,
        "sample_rate": 16000,
        "encoding": "16-bit signed PCM",
        "channels": 1,
        "size": len(audio)
    }
