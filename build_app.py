"""Cross-platform build script for Cisco Ringtone Converter."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APP_NAME = "Cisco Ringtone Converter"


def main():
    if sys.platform == "win32":
        icon = ROOT / "assets" / "app.ico"
        ffmpeg_name = "ffmpeg.exe"
    elif sys.platform == "darwin":
        icon = ROOT / "assets" / "app.icns"
        ffmpeg_name = "ffmpeg"
    elif sys.platform.startswith("linux"):
        icon = ROOT / "assets" / "app.png"
        ffmpeg_name = "ffmpeg"
    else:
        raise SystemExit("Unsupported operating system.")

    if not icon.is_file():
        raise SystemExit(f"Missing application icon: {icon}")

    command = [
        sys.executable,
        "-m", "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onedir",
        "--windowed",
        "--name", APP_NAME,
        "--collect-all", "customtkinter",
        "--collect-all", "tkinterdnd2",
        "--add-data", "assets:assets",
        "--add-data", "licenses:licenses",
        "--add-data", "LICENSE:.",
        "--add-data", "THIRD-PARTY-NOTICES.txt:.",
    ]

    if sys.platform in ("win32", "darwin"):
        command.extend(["--icon", str(icon)])

    ffmpeg = ROOT / "bin" / ffmpeg_name

    if ffmpeg.is_file():
        command.extend([
            "--add-binary", f"{ffmpeg}:bin"
        ])
    else:
        print("WARNING: Native bundled FFmpeg not found.")
        print("The application will require external FFmpeg.")

    command.append(str(ROOT / "Cisco-Ringtone-Converter.py"))

    print("Building:", APP_NAME)
    print("Platform:", sys.platform)

    subprocess.run(command, cwd=ROOT, check=True)

    print("PASS: Application build completed.")
    print("Output:", ROOT / "dist")


if __name__ == "__main__":
    main()
