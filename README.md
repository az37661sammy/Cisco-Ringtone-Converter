# Cisco Ringtone Converter

A free, open-source Windows application for converting audio files into custom ringtones for compatible Cisco IP phones.

Developed by **az37661sammy**.

## Features

- Convert audio to Cisco RAW and RWB ringtone formats.
- Support for MP3, WAV, FLAC, M4A, OGG, AAC and WMA.
- Drag-and-drop audio file selection.
- Traditional file browsing.
- Select the starting position and duration.
- Convert full-length audio files.
- Adjustable audio volume from 0% to 200%.
- Preview converted ringtones before saving.
- Stop audio playback at any time.
- Automatic playback status updates.
- Built-in About & Licenses interface.
- View and export third-party license files.
- Automatic audio formatting.
- Modern dark-themed graphical interface.
- Completely offline operation.
- Custom FFmpeg 8.0.3 conversion engine.
- No separate Python or FFmpeg installation required when using the Windows executables.

## Supported Ringtone Formats

| Specification | RAW | RWB |
|---|---|---|
| Sample rate | 8,000 Hz | 16,000 Hz |
| Channels | Mono | Mono |
| Encoding | G.711 mu-law | 16-bit signed PCM (little-endian) |
| Minimum selectable duration | 0.03 seconds | 0.015 seconds |
| Maximum selectable duration | No fixed limit | No fixed limit |
| Full-length conversion | Supported | Supported |
| File extension | .raw | .rwb |

The application does not impose a fixed maximum ringtone duration.

**Compatibility Notice:** Individual Cisco phone models and firmware versions may impose their own ringtone duration, file size and formatting restrictions. Successful conversion does not guarantee that a phone will accept or play the entire ringtone.

## Windows Downloads

Two distribution options are provided:

- **Cisco-Ringtone-Converter-Setup.exe** - Windows installer with Start Menu shortcuts, optional desktop shortcut and uninstall support.
- **Cisco-Ringtone-Converter-Portable.exe** - Standalone executable that does not require installation.

Both executables are intended for Windows x64.

Tested on Windows 11 x64. Other Windows versions have not been verified.

Administrator privileges are not normally required.

For drag-and-drop functionality, run the application without administrator privileges.

The executables are not digitally signed. Windows SmartScreen may display a warning.

Downloads are provided on the [GitHub Releases](https://github.com/az37661sammy/Cisco-Ringtone-Converter/releases) page.

## How to Use

1. Open Cisco Ringtone Converter.
2. Drag and drop an audio file or use the Browse button.
3. Select RAW or RWB.
4. Enter the desired starting position in seconds.
5. Enter the desired duration in seconds, or enter `full` to convert the remaining audio.
6. Adjust the volume.
7. Preview the ringtone.
8. Click Convert and save the output file.

The converted ringtone can then be added to your Cisco phone provisioning environment.

## Running From Source

Requires Python 3.12, the required Python packages and a compatible FFmpeg executable.

Install the Python dependencies:

```powershell
python -m pip install -r requirements.txt
```

Place a compatible FFmpeg executable in:

```text
bin/ffmpeg.exe
```

Alternatively, install FFmpeg on your system PATH or specify its location using the `CISCO_FFMPEG_PATH` environment variable.

Launch the application:

```powershell
python Cisco-Ringtone-Converter.py
```

## FFmpeg

This project uses a custom Windows x64 build of FFmpeg 8.0.3 with GPL and nonfree components disabled.

FFmpeg operates as a separate executable.

The corresponding FFmpeg source code, original source signature, build configuration, compilation script, checksums and build instructions are provided alongside the binary release in:

**FFmpeg-8.0.3-Source.zip**

SHA256 checksums for release downloads are provided in **SHA256SUMS.txt**.

Users may replace the bundled FFmpeg executable with a compatible build by setting the `CISCO_FFMPEG_PATH` environment variable.

Official FFmpeg website: https://ffmpeg.org/

This software is based in part on the work of the Independent JPEG Group.

## Privacy

Audio conversion takes place locally on your computer.

No audio files are uploaded to an external service.

An internet connection is not required for audio conversion.

## License

Copyright (c) 2026 az37661sammy

The application source code is licensed under the MIT License.

The custom FFmpeg executable is separately licensed under the GNU Lesser General Public License version 2.1 or later.

Third-party components retain their respective licenses.

See [LICENSE](LICENSE), [THIRD-PARTY-NOTICES.txt](THIRD-PARTY-NOTICES.txt) and the [licenses](licenses/) directory.

## Disclaimer

This is an independent community-developed project.
It is not affiliated with, endorsed by or sponsored by Cisco Systems, Inc.

Cisco and related trademarks belong to their respective owners.

## Developer

GitHub: https://github.com/az37661sammy
