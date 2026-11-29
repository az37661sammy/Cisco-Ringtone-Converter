import subprocess
from pathlib import Path
import imageio_ffmpeg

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
    duration=2.01,
    volume=100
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

    if not 0.03 <= duration <= 2.01:
        raise ValueError("Duration must be between 0.03 and 2.01 seconds.")

    if not 0 <= volume <= 200:
        raise ValueError("Volume must be between 0 and 200 percent.")

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

    command = [
        ffmpeg,
        "-hide_banner",
        "-loglevel", "error",
        "-nostdin",
        "-ss", str(start_time),
        "-i", str(source),
        "-t", str(duration),
        "-vn",
        "-ac", "1",
        "-ar", str(SAMPLE_RATE),
        "-af", f"volume={volume / 100}",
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

    audio = result.stdout[:MAX_SAMPLES]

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
    duration=9.99,
    volume=100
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

    if not 0.015 <= duration <= 9.99:
        raise ValueError("Duration must be between 0.015 and 9.99 seconds.")

    if not 0 <= volume <= 200:
        raise ValueError("Volume must be between 0 and 200 percent.")

    command = [
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-hide_banner",
        "-loglevel", "error",
        "-nostdin",
        "-ss", str(start_time),
        "-i", str(source),
        "-t", str(duration),
        "-vn",
        "-ac", "1",
        "-ar", "16000",
        "-af", f"volume={volume / 100}",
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

    audio = result.stdout[:319680]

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
