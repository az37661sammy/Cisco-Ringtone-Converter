# Cisco Ringtone Converter

A free, open-source Windows application for converting audio files into custom ringtones for compatible Cisco IP phones.

Developed by **az37661sammy**.

## Features

- Convert audio to Cisco RAW and RWB ringtone formats.
- Support for MP3, WAV, FLAC, M4A, OGG, AAC and WMA.
- Select the starting position and duration.
- Adjustable audio volume.
- Preview converted ringtones before saving.
- Automatic audio formatting.
- Modern dark-themed graphical interface.
- Completely offline operation.
- No separate Python or FFmpeg installation required when using the Windows executables.

## Supported Ringtone Formats

| Specification | RAW | RWB |
|---|---|---|
| Sample rate | 8,000 Hz | 16,000 Hz |
| Channels | Mono | Mono |
| Encoding | G.711 mu-law | 16-bit PCM |
| Maximum output duration | 2.01 seconds | 9.99 seconds |
| File extension | .raw | .rwb |

Compatibility may vary depending on the phone model and firmware.

## Windows Downloads

Two distribution options are planned:

- **Cisco-Ringtone-Converter-Setup.exe** - Windows installer with Start Menu shortcuts, optional desktop shortcut and uninstall support.
- **Cisco-Ringtone-Converter-Portable.exe** - Standalone executable that does not require installation.

Administrator privileges are not normally required.

The executables are not digitally signed. Windows SmartScreen may display a warning.

## How to Use

1. Open Cisco Ringtone Converter.
2. Browse for an audio file.
3. Select RAW or RWB.
4. Enter the desired starting position.
5. Select the ringtone duration.
6. Adjust the volume.
7. Preview the ringtone.
8. Click Convert and save the output file.

The converted ringtone can then be added to your Cisco phone provisioning environment.

## Running From Source

Requires Python 3.12 and the required Python packages.

    python -m pip install -r requirements.txt
    python Cisco-Ringtone-Converter.py

## Privacy

Audio conversion takes place locally on your computer.
No audio files are uploaded to an external service.

## License

Copyright (c) 2026 az37661sammy

The application source code is licensed under the MIT License.

FFmpeg is separately licensed under the GNU General Public License version 3 or later.

Third-party components retain their respective licenses.
See LICENSE, THIRD-PARTY-NOTICES.txt and the licenses directory.

## Disclaimer

This is an independent community-developed project.
It is not affiliated with, endorsed by or sponsored by Cisco Systems, Inc.

Cisco and related trademarks belong to their respective owners.

## Developer

GitHub: https://github.com/az37661sammy
