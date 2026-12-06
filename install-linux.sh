#!/usr/bin/env bash
set -euo pipefail

APP_NAME="Cisco Ringtone Converter"
SOURCE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
DEST="$DATA_HOME/cisco-ringtone-converter"
DESKTOP_DIR="$DATA_HOME/applications"

if [ ! -x "$SOURCE/$APP_NAME" ]; then
    echo "ERROR: Application executable not found."
    exit 1
fi

if [ ! -d "$SOURCE/_internal" ]; then
    echo "ERROR: Application dependencies not found."
    exit 1
fi

if [ ! -f "$SOURCE/_internal/assets/app.png" ]; then
    echo "ERROR: Application icon not found."
    exit 1
fi

if [ "$SOURCE" = "$DEST" ]; then
    echo "Application is already in the installation directory."
    exit 0
fi

echo "Installing $APP_NAME..."
mkdir -p "$DEST" "$DESKTOP_DIR"

cp -a "$SOURCE/." "$DEST/"

chmod +x "$DEST/$APP_NAME"

cat > "$DESKTOP_DIR/cisco-ringtone-converter.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Cisco Ringtone Converter
Comment=Create compatible ringtones for Cisco IP phones
Exec="$DEST/$APP_NAME"
Icon=$DEST/_internal/assets/app.png
Terminal=false
Categories=AudioVideo;Audio;Utility;
StartupNotify=true
EOF

chmod 644 "$DESKTOP_DIR/cisco-ringtone-converter.desktop"

echo
echo "Installation completed successfully."
echo "Open Cisco Ringtone Converter from your Applications menu."
