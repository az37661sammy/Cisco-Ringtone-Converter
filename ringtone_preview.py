"""Local RAW/RWB ringtone preview backend for Cisco Ringtone Converter v1.3.0.

Decodes existing Cisco ringtone files to a temporary WAV using FFmpeg, then
plays them using a local OS audio player. No uploads or file modifications.
The GUI should call stop() before closing or replacing a preview.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import threading
import wave
from pathlib import Path

_FORMATS = {
    ".raw": ("mulaw", "8000"),
    ".rwb": ("s16le", "16000"),
}


class RingtonePreview:
    """Own one audio preview and its temporary WAV file."""

    def __init__(self):
        self._temporary: tempfile.TemporaryDirectory | None = None
        self._player: subprocess.Popen | None = None
        self._using_winsound = False
        self._lock = threading.RLock()

    def play(self, filename: str | Path) -> float:
        """Play one RAW/RWB file; return its decoded duration in seconds.

        Decoding runs synchronously. Call from a GUI worker thread if long files
        may be selected; schedule GUI updates on the main Tk thread.
        """
        path = Path(filename).expanduser().resolve(strict=True)
        if not path.is_file():
            raise ValueError("Ringtone is not a regular file")
        fmt = _FORMATS.get(path.suffix.lower())
        if fmt is None:
            raise ValueError("Only Cisco .raw and .rwb ringtones can be previewed")
        with self._lock:
            self.stop()
            from converter import get_ffmpeg_exe
            self._temporary = tempfile.TemporaryDirectory(prefix="cisco-ringtone-preview-")
            wav = Path(self._temporary.name) / "preview.wav"
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            try:
                subprocess.run(
                    [str(get_ffmpeg_exe()), "-hide_banner", "-loglevel", "error",
                     "-f", fmt[0], "-ar", fmt[1], "-ac", "1",
                     "-i", str(path), "-c:a", "pcm_s16le", "-y", str(wav)],
                    check=True, capture_output=True, timeout=120,
                    creationflags=creationflags,
                )
                with wave.open(str(wav), "rb") as reader:
                    duration = reader.getnframes() / reader.getframerate()
                if sys.platform == "win32":
                    import winsound
                    winsound.PlaySound(str(wav), winsound.SND_FILENAME | winsound.SND_ASYNC)
                    self._using_winsound = True
                else:
                    if sys.platform == "darwin":
                        player = shutil.which("afplay")
                        args = [player, str(wav)] if player else None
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
                        raise RuntimeError("No supported local audio player found (afplay/ffplay/paplay/aplay)")
                    self._player = subprocess.Popen(
                        args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                        creationflags=creationflags,
                    )
                return duration
            except Exception:
                self.stop()
                raise

    def stop(self) -> None:
        """Stop the preview and delete its temporary decoded WAV."""
        with self._lock:
            if self._using_winsound:
                import winsound
                winsound.PlaySound(None, 0)
                self._using_winsound = False
            if self._player is not None:
                if self._player.poll() is None:
                    self._player.terminate()
                    try:
                        self._player.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        self._player.kill()
                        self._player.wait(timeout=2)
                self._player = None
            if self._temporary is not None:
                self._temporary.cleanup()
                self._temporary = None

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.stop()
