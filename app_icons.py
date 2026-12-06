"""Platform-aware application window icon handling."""

import sys
import tkinter as tk
from pathlib import Path


def _asset_path(filename):
    base = Path(getattr(
        sys, "_MEIPASS", Path(__file__).resolve().parent
    ))
    return base / "assets" / filename


def apply_app_icon(window, delayed=True):
    """Apply the project icon to a Tk or CustomTkinter window."""

    def apply():
        try:
            if not window.winfo_exists():
                return

            if sys.platform == "win32":
                icon = _asset_path("app.ico")
                if icon.is_file():
                    window.iconbitmap(str(icon))
            else:
                icon = _asset_path("app.png")
                if icon.is_file():
                    image = tk.PhotoImage(file=str(icon))
                    window.iconphoto(True, image)
                    window._app_icon_image = image

        except (tk.TclError, OSError):
            pass

    apply()

    if delayed:
        window.after(200, apply)
