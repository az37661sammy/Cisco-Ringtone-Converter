"""Local, temporary selected-audio playback for Advanced Waveform Editor.

Playback only: no source edits, uploads, or persistent output files.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from audio_fades import build_audio_filter


class SelectionPreview:
    def __init__(self):
        self._temporary = None
        self._process = None
        self._winsound = False

    def play_range(self, source: str | Path, start: float, end: float,
                   fade_in: float = 0.0, fade_out: float = 0.0) -> float:
        self.stop()
        source = Path(source)
        if not source.is_file():
            raise FileNotFoundError(f"Audio file not found: {source}")
        if start < 0 or end <= start:
            raise ValueError("Select a valid audio range first.")
        # Prevent a very long preview from blocking the interface.
        duration = min(30.0, end - start)
        filter_chain = build_audio_filter(100, fade_in, fade_out, duration)
        from converter import get_ffmpeg_exe
        self._temporary = tempfile.TemporaryDirectory(prefix="cisco-advanced-preview-")
        wav = Path(self._temporary.name) / "selection.wav"
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        command = [
            str(get_ffmpeg_exe()), "-nostdin", "-hide_banner", "-loglevel", "error",
            "-ss", str(start), "-i", str(source), "-t", str(duration),
            "-vn", "-ac", "1", "-ar", "16000", "-af", filter_chain,
            "-c:a", "pcm_s16le",
            "-y", str(wav),
        ]
        try:
            subprocess.run(command, capture_output=True, check=True, timeout=60,
                           creationflags=flags)
            with wave.open(str(wav), "rb") as reader:
                actual = reader.getnframes() / reader.getframerate()
            if actual <= 0:
                raise ValueError("No playable audio in the selected range.")
            if sys.platform == "win32":
                import winsound
                winsound.PlaySound(str(wav), winsound.SND_FILENAME | winsound.SND_ASYNC)
                self._winsound = True
            else:
                if sys.platform == "darwin":
                    exe = shutil.which("afplay")
                    args = [exe, str(wav)] if exe else None
                else:
                    ffplay = shutil.which("ffplay")
                    paplay = shutil.which("paplay")
                    aplay = shutil.which("aplay")
                    if ffplay:
                        args = [ffplay, "-nodisp", "-autoexit", "-loglevel", "quiet", str(wav)]
                    elif paplay:
                        args = [paplay, str(wav)]
                    elif aplay:
                        args = [aplay, "-q", str(wav)]
                    else:
                        args = None
                if not args:
                    raise RuntimeError("No local audio player found (afplay/ffplay/paplay/aplay).")
                self._process = subprocess.Popen(args, stdout=subprocess.DEVNULL,
                                                 stderr=subprocess.DEVNULL,
                                                 creationflags=flags)
            return actual
        except Exception:
            self.stop()
            raise

    def stop(self) -> None:
        if self._winsound:
            import winsound
            winsound.PlaySound(None, 0)
            self._winsound = False
        if self._process is not None:
            if self._process.poll() is None:
                self._process.terminate()
                try:
                    self._process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    self._process.kill()
                    self._process.wait(timeout=2)
            self._process = None
        if self._temporary is not None:
            self._temporary.cleanup()
            self._temporary = None
