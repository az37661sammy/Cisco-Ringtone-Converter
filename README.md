# Cisco Ringtone Converter

A free, open-source, cross-platform application for Windows, macOS and Linux that converts audio files into custom ringtones for compatible Cisco IP phones.

Developed by **az37661sammy**.

## Supported Platforms

| Operating System | Architecture | Support |
|---|---|---|
| Windows | x64 | Supported |
| macOS | Intel x64 | Supported |
| macOS | Apple Silicon ARM64 | Supported |
| Linux | x64 | Supported |

All three operating systems are officially supported.

Packaged applications include Python and FFmpeg.
No separate installation of either component is required.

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
- Modern graphical interface with appearance settings.
- Local audio conversion without an internet connection.
- Built-in Standard Waveform Editor.
- Advanced Waveform Editor.
- Audio fade-in and fade-out controls.
- Cisco phone profiles and ringtone validation.
- Local conversion history.
- Ringtone library management.
- One-click ringtone ZIP package export.
- Ringlist generation.
- Cross-platform application support.
- Bundled FFmpeg conversion engine.
- No separate Python or FFmpeg installation required.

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

- **Cisco-Ringtone-Converter-v1.3.0-Setup.exe** - Windows installer with Start Menu shortcuts, optional desktop shortcut and uninstall support.
- **Cisco-Ringtone-Converter-Portable.exe** - Standalone executable that does not require installation.

Both executables are intended for Windows x64.

Tested on Windows 11 x64. Other Windows versions have not been verified.

Administrator privileges are not normally required.

For drag-and-drop functionality, run the application without administrator privileges.

The executables are not digitally signed. Windows SmartScreen may display a warning.

Downloads are provided on the [GitHub Releases](https://github.com/az37661sammy/Cisco-Ringtone-Converter/releases) page.

## macOS Downloads

Two native macOS packages are available:

- **Cisco-Ringtone-Converter-macOS-Intel.dmg** - Intel Macs.
- **Cisco-Ringtone-Converter-macOS-ARM64.dmg** - Apple Silicon Macs.

### Installation

1. Download the appropriate DMG from GitHub Releases.
2. Open the DMG.
3. Drag Cisco Ringtone Converter into Applications.
4. Launch the application from Applications.

The application uses ad-hoc code signing and is not notarized
by Apple.

If macOS displays an unidentified developer warning:

1. Dismiss the warning.
2. Open System Settings > Privacy & Security.
3. On older macOS versions, open System Preferences >
   Security & Privacy > General.
4. Select Open Anyway and confirm the prompt.

Only approve the application if you trust its source and
downloaded it from the official GitHub repository.

No Terminal commands or system-wide security changes are required.

### Compatibility

Intel macOS High Sierra 10.13 has been successfully tested.

Native packages are provided for both Intel and Apple Silicon.
Additional runtime testing across macOS versions and hardware
is welcomed.

## Linux Downloads

**Cisco-Ringtone-Converter-Linux-x64.tar.gz**

The Linux x64 package is built using Ubuntu 22.04.

### Portable Mode

1. Download and extract the archive.
2. Open the Cisco Ringtone Converter folder.
3. Launch the Cisco Ringtone Converter executable.

### Installation Mode

1. Extract the downloaded archive.
2. Open a Terminal inside the extracted application folder.
3. Run:

       bash install-linux.sh

4. Launch Cisco Ringtone Converter from the Applications menu.

The installation helper installs the application for the
current user and creates an Applications menu shortcut.

Administrator privileges are not required.

Both portable and installed operation have been successfully
tested on Ubuntu. Compatibility with other Linux distributions
may vary.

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
bin/ffmpeg.exe  (Windows)
bin/ffmpeg      (macOS and Linux)
```

Alternatively, install FFmpeg on your system PATH or specify its location using the `CISCO_FFMPEG_PATH` environment variable.

Launch the application:

```powershell
python Cisco-Ringtone-Converter.py
```

## FFmpeg

This project bundles platform-specific FFmpeg builds:

| Platform | FFmpeg version |
|---|---|
| Windows x64 | 8.0.3 |
| macOS Intel | 7.1.1 |
| macOS Apple Silicon | 7.1.1 |
| Linux x64 | 7.1.1 |

The bundled FFmpeg builds use LGPL-compatible configurations
without GPL or nonfree components.

FFmpeg operates as a separate executable.

The corresponding FFmpeg source code, original source signature, build configuration, compilation script, checksums and build instructions are provided alongside the binary release in:

**FFmpeg-8.0.3-Source.zip** (Windows)

The macOS and Linux packages include the corresponding
FFmpeg 7.1.1 source archive, license and build information
in their bundled licenses/native-ffmpeg/ directory.

Native FFmpeg build instructions are maintained in
[the GitHub Actions workflow](.github/workflows/build-macos-linux.yml).

SHA256 checksums are provided alongside release downloads.

Users may replace the bundled FFmpeg executable with a compatible build by setting the `CISCO_FFMPEG_PATH` environment variable.

Official FFmpeg website: https://ffmpeg.org/

This software is based in part on the work of the Independent JPEG Group.

## Privacy

Audio conversion takes place locally on your computer.

No audio files are uploaded to an external service.

An internet connection is not required for audio conversion.

Conversion history and ringtone library information are stored
locally on your computer.

The application does not collect usage telemetry.

An internet connection may be used when checking GitHub
for application updates.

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
