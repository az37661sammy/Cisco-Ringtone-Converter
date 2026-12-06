import customtkinter as ctk
from tkinterdnd2 import DND_FILES, TkinterDnD
from tkinter import filedialog, messagebox
from pathlib import Path
import subprocess
import tempfile
import winsound
import wave
import webbrowser
import zipfile
import json
import os

from converter import convert_to_raw, convert_to_rwb, SUPPORTED_FORMATS
from phone_profiles import PROFILES, get_profile, validate_planned_duration, validate_file
from conversion_history import record_success
from conversion_history_window import open_conversion_history
from ringtone_library_window import open_ringtone_library
from waveform_editor import open_waveform_editor
from advanced_waveform_editor import open_advanced_waveform_editor
from ringlist_generator import open_ringlist_generator

APP_VERSION = "1.3.0"


def _appearance_settings_file():
    base = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / ".config"))
    return base / "CiscoRingtoneConverter" / "settings.json"


def _load_appearance_preference():
    try:
        data = json.loads(_appearance_settings_file().read_text(encoding="utf-8"))
        value = data.get("appearance", "Dark")
        return value if value in ("Light", "Dark", "System") else "Dark"
    except (OSError, ValueError, TypeError, AttributeError):
        return "Dark"


def _save_appearance_preference(value):
    path = _appearance_settings_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    # Preserve any other settings this app may already have.
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            data = {}
    except (OSError, ValueError, TypeError):
        data = {}
    data["appearance"] = value
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


ctk.set_appearance_mode(_load_appearance_preference().lower())
ctk.set_default_color_theme("blue")


class RingtoneConverter(ctk.CTk, TkinterDnD.DnDWrapper):

    def __init__(self):
        super().__init__()
        self.TkdndVersion = TkinterDnD._require(self)

        self.title("Cisco Ringtone Converter")
        self.iconbitmap(str(Path(getattr(__import__("sys"), "_MEIPASS", Path(__file__).resolve().parent)) / "assets" / "app.ico"))
        self.geometry("720x800")
        self.minsize(680, 800)

        self.source_file = None
        self.preview_audio = None
        self.preview_timer = None

        self.start_time = ctk.StringVar(value="0.00")
        self.duration = ctk.StringVar(value="30.00")
        self.volume = ctk.DoubleVar(value=100)

        self.output_format = ctk.StringVar(value="RAW")
        self.advanced_fade_in = 0.0
        self.advanced_fade_out = 0.0
        self.advanced_fade_source = None
        self.phone_profile_key = ctk.StringVar(value="manual")
        self.build_interface()
        self.output_format.trace_add("write", lambda *_: self.after_idle(self._update_profile_guidance))
        self.duration.trace_add("write", lambda *_: self.after_idle(self._update_profile_guidance))
        self._update_profile_guidance()
        self.protocol("WM_DELETE_WINDOW", self.close_app)
        self.after(2500, self._begin_github_update_check)

    def change_appearance(self, value):
        if value not in ("Light", "Dark", "System"):
            return
        ctk.set_appearance_mode(value.lower())
        try:
            _save_appearance_preference(value)
        except OSError as exc:
            messagebox.showwarning("Appearance Preference", f"Could not save appearance preference:\n{exc}")

    def _begin_github_update_check(self):
        """Check in a background worker; keep all Tk UI calls on the main thread."""
        import queue
        import threading
        from github_update_checker import check_for_update

        self._github_update_result = queue.Queue(maxsize=1)

        def worker():
            self._github_update_result.put(check_for_update(APP_VERSION))

        threading.Thread(target=worker, daemon=True, name="GitHubUpdateCheck").start()
        self.after(250, self._finish_github_update_check)

    def _finish_github_update_check(self):
        import queue
        try:
            release = self._github_update_result.get_nowait()
        except queue.Empty:
            self.after(250, self._finish_github_update_check)
            return

        if release and messagebox.askyesno(
            "Cisco Ringtone Converter Update Available",
            f"A newer version ({release['version']}) is available on GitHub.\n\n"
            f"You have version {APP_VERSION}.\n\n"
            "Would you like to open its official GitHub release page?",
            parent=self,
        ):
            webbrowser.open(release["url"])

    def close_app(self):
        self.stop_preview()
        self.destroy()

    def build_interface(self):

        ctk.CTkLabel(
            self,
            text="Cisco Ringtone Converter",
            font=ctk.CTkFont(size=30, weight="bold")
        ).pack(pady=(25, 5))

        ctk.CTkLabel(
            self,
            text="Extended ringtone lengths depend on phone compatibility",
            text_color="gray"
        ).pack(pady=(0, 20))

        appearance_row = ctk.CTkFrame(self, fg_color="transparent")
        appearance_row.pack(fill="x", padx=30, pady=(0, 4))
        ctk.CTkLabel(appearance_row, text="Appearance:").pack(side="left")
        self.appearance_menu = ctk.CTkOptionMenu(
            appearance_row,
            values=["Light", "Dark", "System"],
            command=self.change_appearance,
            width=130
        )
        self.appearance_menu.set(_load_appearance_preference())
        self.appearance_menu.pack(side="left", padx=(12, 0))

        panel = ctk.CTkScrollableFrame(self, corner_radius=12)
        panel.pack(fill="both", expand=True, padx=25, pady=10)

        ctk.CTkLabel(
            panel,
            text="Source audio file",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(anchor="w", padx=20, pady=(20, 8))

        self.drop_zone = ctk.CTkFrame(
            panel,
            height=90,
            corner_radius=10,
            border_width=2,
            border_color="#367BB0"
        )
        self.drop_zone.pack(fill="x", padx=20, pady=(0, 12))

        self.drop_title = ctk.CTkLabel(
            self.drop_zone,
            text="Drag & Drop Audio File Here",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#559ED8"
        )
        self.drop_title.pack(pady=(12, 2))

        self.drop_subtitle = ctk.CTkLabel(
            self.drop_zone,
            text="MP3, WAV, FLAC, M4A, OGG, AAC, WMA",
            text_color="gray"
        )
        self.drop_subtitle.pack(pady=(0, 12))

        for widget in (
            self.drop_zone,
            self.drop_title,
            self.drop_subtitle
        ):
            widget.drop_target_register(DND_FILES)
            widget.dnd_bind("<<Drop>>", self.drop_file)
            widget.dnd_bind("<<DropEnter>>", self.drag_enter)
            widget.dnd_bind("<<DropLeave>>", self.drag_leave)

        file_row = ctk.CTkFrame(panel, fg_color="transparent")
        file_row.pack(fill="x", padx=20)

        self.file_entry = ctk.CTkEntry(
            file_row,
            placeholder_text="Select an audio file..."
        )
        self.file_entry.pack(side="left", fill="x", expand=True)

        ctk.CTkButton(
            file_row,
            text="Browse",
            width=90,
            command=self.browse_file
        ).pack(side="right", padx=(10, 0))

        ctk.CTkLabel(
            panel,
            text="Cisco phone profile (optional)",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(anchor="w", padx=20, pady=(15, 6))

        self.profile_labels = {profile.label: profile.key for profile in PROFILES}
        self.profile_menu = ctk.CTkOptionMenu(
            panel,
            values=list(self.profile_labels),
            command=self._change_phone_profile,
        )
        self.profile_menu.pack(fill="x", padx=20, pady=(0, 6))
        self.profile_menu.set(PROFILES[0].label)
        self.profile_note = ctk.CTkLabel(
            panel,
            text=PROFILES[0].description,
            anchor="w", justify="left", wraplength=560,
            text_color="gray",
        )
        self.profile_note.pack(fill="x", padx=20, pady=(0, 7))

        ctk.CTkLabel(
            panel,
            text="Output format",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(anchor="w", padx=20, pady=(15, 8))

        ctk.CTkSegmentedButton(
            panel,
            values=["RAW", "RWB"],
            variable=self.output_format,
            command=self.update_format
        ).pack(fill="x", padx=20, pady=5)

        ctk.CTkLabel(
            panel,
            text="Ringtone trimming",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(anchor="w", padx=20, pady=(20, 8))

        trim = ctk.CTkFrame(panel, fg_color="transparent")
        trim.pack(fill="x", padx=20)

        ctk.CTkLabel(trim, text="Start (seconds)").grid(
            row=0, column=0, padx=5, sticky="w"
        )

        ctk.CTkLabel(trim, text="Duration (seconds or full)").grid(
            row=0, column=1, padx=5, sticky="w"
        )

        ctk.CTkEntry(
            trim,
            textvariable=self.start_time,
            width=150
        ).grid(row=1, column=0, padx=5, pady=5)

        ctk.CTkEntry(
            trim,
            textvariable=self.duration,
            width=150
        ).grid(row=1, column=1, padx=5, pady=5)

        ctk.CTkButton(
            panel,
            text="Visual Waveform Editor",
            height=40,
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self._open_standard_editor
        ).pack(fill="x", padx=20, pady=(4, 8))

        ctk.CTkButton(
            panel,
            text="Advanced Waveform Editor",
            height=40,
            font=ctk.CTkFont(size=15, weight="bold"),
            command=lambda: open_advanced_waveform_editor(self)
        ).pack(fill="x", padx=20, pady=(0, 8))

        self.volume_label = ctk.CTkLabel(
            panel,
            text="Volume: 100%"
        )
        self.volume_label.pack(anchor="w", padx=20, pady=(15, 0))

        ctk.CTkSlider(
            panel,
            from_=0,
            to=200,
            variable=self.volume,
            command=self.update_volume
        ).pack(fill="x", padx=20, pady=10)

        preview_row = ctk.CTkFrame(panel, fg_color="transparent")
        preview_row.pack(fill="x", padx=20, pady=5)

        ctk.CTkButton(
            preview_row,
            text="Preview Ringtone",
            command=self.preview
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            preview_row,
            text="Stop",
            width=80,
            fg_color="#555555",
            command=self.stop_preview
        ).pack(side="left")

        specs = ctk.CTkFrame(panel)
        specs.pack(fill="x", padx=20, pady=15)

        self.specs_title = ctk.CTkLabel(
            specs,
            text="Cisco RAW Output Format",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        self.specs_title.pack(pady=(10, 5))

        self.specs_text = ctk.CTkLabel(
            specs,
            text=(
                "8,000 Hz  |  G.711 mu-law  |  Mono\n"
                "8-bit  |  Custom duration supported"
            )
        )
        self.specs_text.pack(pady=(0, 10))

        self.convert_button = ctk.CTkButton(
            panel,
            text="Convert to Cisco RAW",
            height=45,
            font=ctk.CTkFont(size=17, weight="bold"),
            command=self.convert
        )
        self.convert_button.pack(fill="x", padx=20, pady=10)
        ctk.CTkButton(
            panel,
            text="Ringlist XML Generator",
            height=45,
            font=ctk.CTkFont(size=17, weight="bold"),
            command=lambda: open_ringlist_generator(self)
        ).pack(fill="x", padx=20, pady=(0, 10))


        ctk.CTkButton(
            panel,
            text="Conversion History",
            height=45,
            font=ctk.CTkFont(size=17, weight="bold"),
            command=lambda: open_conversion_history(self)
        ).pack(fill="x", padx=20, pady=(0, 10))

        ctk.CTkButton(
            panel,
            text="Ringtone Library",
            height=45,
            font=ctk.CTkFont(size=17, weight="bold"),
            command=lambda: open_ringtone_library(self)
        ).pack(fill="x", padx=20, pady=(0, 10))

        self.status = ctk.CTkLabel(
            panel,
            text="Ready",
            text_color="gray",
            wraplength=580
        )
        self.status.pack(pady=(5, 15))

        ctk.CTkLabel(
            self,
            text=f"Cisco Ringtone Converter | v{APP_VERSION}",
            text_color="gray",
            font=ctk.CTkFont(size=12)
        ).pack(pady=12)

        ctk.CTkButton(
            self,
            text="About & Licenses",
            width=160,
            height=28,
            fg_color="transparent",
            border_width=1,
            command=self.show_about
        ).pack(pady=(0, 12))

    def _set_child_window_icon(self, window):
        """Apply the application icon to secondary windows."""
        import sys

        base = Path(getattr(
            sys, "_MEIPASS", Path(__file__).resolve().parent
        ))
        icon = base / "assets" / "app.ico"

        if icon.is_file():
            def apply_icon():
                try:
                    if window.winfo_exists():
                        window.iconbitmap(str(icon))
                except Exception:
                    pass

            apply_icon()
            window.after(200, apply_icon)

    def show_about(self):
        existing = getattr(self, "about_window", None)

        if existing is not None and existing.winfo_exists():
            existing.lift()
            existing.focus()
            return

        window = ctk.CTkToplevel(self)
        self.about_window = window
        window.title("About & Licenses")
        self._set_child_window_icon(window)
        window.geometry("480x580")
        window.minsize(440, 540)
        window.transient(self)

        panel = ctk.CTkScrollableFrame(window)
        panel.pack(fill="both", expand=True, padx=15, pady=15)

        ctk.CTkLabel(
            panel,
            text="Cisco Ringtone Converter",
            font=ctk.CTkFont(size=24, weight="bold")
        ).pack(pady=(15, 5))

        ctk.CTkLabel(
            panel,
            text=f"Version {APP_VERSION}\nDeveloped by az37661sammy"
        ).pack(pady=5)

        ctk.CTkLabel(
            panel,
            text="Application License: MIT\n"
                 "FFmpeg 8.0.3: LGPL 2.1 or later"
        ).pack(pady=15)

        root = Path(__file__).resolve().parent

        actions = [
            ("View Application License",
             lambda: self.view_license(root / "LICENSE")),
            ("View Third-Party Notices",
             lambda: self.view_license(
                 root / "THIRD-PARTY-NOTICES.txt")),
            ("View FFmpeg License",
             lambda: self.view_license(
                 root / "licenses" / "FFmpeg-LGPL-2.1.txt")),
            ("Export All License Files",
             self.export_licenses),
            ("GitHub Repository",
             lambda: webbrowser.open(
                 "https://github.com/az37661sammy/"
                 "Cisco-Ringtone-Converter")),
            ("FFmpeg Source Code",
             lambda: webbrowser.open(
                 "https://github.com/FFmpeg/FFmpeg"))
        ]

        for label, action in actions:
            ctk.CTkButton(
                panel,
                text=label,
                command=action,
                height=34
            ).pack(fill="x", padx=20, pady=5)

        ctk.CTkLabel(
            panel,
            text="Independent community project.\n"
                 "Not affiliated with Cisco Systems, Inc.",
            text_color="gray",
            wraplength=380
        ).pack(pady=15)

    def view_license(self, path):
        try:
            content = path.read_text(
                encoding="utf-8-sig", errors="replace"
            )

            window = ctk.CTkToplevel(self)
            window.title(path.name)
            self._set_child_window_icon(window)
            window.geometry("720x600")
            window.transient(self.about_window)

            viewer = ctk.CTkTextbox(window, wrap="word")
            viewer.pack(
                fill="both", expand=True, padx=15, pady=15
            )
            viewer.insert("1.0", content)
            viewer.configure(state="disabled")

        except Exception as error:
            messagebox.showerror(
                "License Error", str(error),
                parent=self.about_window
            )

    def export_licenses(self):
        try:
            root = Path(__file__).resolve().parent

            output = filedialog.asksaveasfilename(
                parent=self.about_window,
                title="Export License Files",
                initialfile="Cisco-Ringtone-Converter-Licenses.zip",
                defaultextension=".zip",
                filetypes=[("ZIP archive", "*.zip")]
            )

            if not output:
                return

            files = [
                root / "LICENSE",
                root / "THIRD-PARTY-NOTICES.txt"
            ]

            files.extend(
                p for p in (root / "licenses").rglob("*")
                if p.is_file()
            )

            with zipfile.ZipFile(
                output, "w", zipfile.ZIP_DEFLATED
            ) as archive:
                for file in files:
                    archive.write(
                        file, file.relative_to(root).as_posix()
                    )

            messagebox.showinfo(
                "Export Successful",
                "License files saved to:\\n" + output,
                parent=self.about_window
            )

        except Exception as error:
            messagebox.showerror(
                "Export Error", str(error),
                parent=self.about_window
            )

    def drag_enter(self, event):
        self.drop_zone.configure(border_color="#65C18C")
        self.drop_title.configure(text="Drop Audio File Here")
        return "copy"

    def drag_leave(self, event):
        self.drop_zone.configure(border_color="#367BB0")
        self.drop_title.configure(text="Drag & Drop Audio File Here")

    def drop_file(self, event):
        self.drag_leave(event)
        files = self.tk.splitlist(event.data)

        if len(files) != 1:
            messagebox.showwarning(
                "Select One File",
                "Please drop one audio file at a time."
            )
            return "refuse_drop"

        source = Path(files[0])

        if not source.is_file() or source.suffix.lower() not in SUPPORTED_FORMATS:
            messagebox.showerror(
                "Unsupported File",
                "Please drop a supported audio file."
            )
            return "refuse_drop"

        self.stop_preview()
        self.source_file = str(source)
        self.file_entry.delete(0, "end")
        self.file_entry.insert(0, str(source))

        self.status.configure(
            text=f"Audio file selected: {source.name}",
            text_color="#65C18C"
        )
        return "copy"

    def browse_file(self):
        filename = filedialog.askopenfilename(
            title="Select audio file",
            filetypes=[
                ("Audio files", "*.mp3 *.wav *.flac *.m4a *.ogg *.aac *.wma"),
                ("All files", "*.*")
            ]
        )

        if filename:
            self.source_file = filename
            self.file_entry.delete(0, "end")
            self.file_entry.insert(0, filename)
            self.status.configure(
                text="Audio file selected",
                text_color="#65C18C"
            )

    def update_volume(self, value):
        self.volume_label.configure(
            text=f"Volume: {int(value)}%"
        )

    def _open_standard_editor(self):
        # Standard Editor explicitly switches back to no advanced fade effects.
        self.advanced_fade_in = 0.0
        self.advanced_fade_out = 0.0
        self.advanced_fade_source = None
        open_waveform_editor(self)

    def get_settings(self):
        source = self.file_entry.get().strip()

        if not source:
            raise ValueError("Please select an audio file.")

        return {
            "input_file": source,
            "start_time": float(self.start_time.get()),
            "duration": None if self.duration.get().strip().lower() == "full" else float(self.duration.get()),
            "volume": self.volume.get(),
            "fade_in": self.advanced_fade_in if self.advanced_fade_source == str(Path(source).resolve()) else 0.0,
            "fade_out": self.advanced_fade_out if self.advanced_fade_source == str(Path(source).resolve()) else 0.0
        }

    def _change_phone_profile(self, label):
        key = self.profile_labels.get(label, "manual")
        self.phone_profile_key.set(key)
        profile = get_profile(key)
        if profile.recommended_format:
            # Recommend a format, but leave RAW/RWB manually selectable.
            self.output_format.set(profile.recommended_format)
            self.update_format(profile.recommended_format)
        self._update_profile_guidance()

    def _update_profile_guidance(self):
        if not hasattr(self, "profile_note"):
            return
        profile = get_profile(self.phone_profile_key.get())
        try:
            raw = self.duration.get().strip().lower()
            seconds = None if raw == "full" else float(raw)
            result = validate_planned_duration(
                self.output_format.get(), seconds, profile.key
            )
            message = " ".join(result.messages)
        except (ValueError, TypeError) as exc:
            message = f"Enter a valid ringtone duration to check this profile: {exc}"
        self.profile_note.configure(text=profile.description + "\n" + message)

    def update_format(self, value):
        self.stop_preview()

        if value == "RWB":
            pass
            self.specs_title.configure(
                text="Cisco RWB Output Format"
            )
            self.specs_text.configure(
                text="16,000 Hz  |  Signed PCM  |  Mono\n"
                     "16-bit  |  Custom duration supported"
            )
        else:
            pass
            self.specs_title.configure(
                text="Cisco RAW Output Format"
            )
            self.specs_text.configure(
                text="8,000 Hz  |  G.711 mu-law  |  Mono\n"
                     "8-bit  |  Custom duration supported"
            )

        self.convert_button.configure(
            text=f"Convert to Cisco {value}"
        )

        self.status.configure(
            text=f"{value} format selected",
            text_color="gray"
        )

    def get_converter(self):
        if self.output_format.get() == "RWB":
            return convert_to_rwb
        return convert_to_raw

    def preview(self):
        try:
            from converter import get_ffmpeg_exe

            self.stop_preview()
            settings = self.get_settings()
            wideband = self.output_format.get() == "RWB"

            self.preview_folder = tempfile.TemporaryDirectory()
            folder = Path(self.preview_folder.name)

            audio_file = folder / (
                "preview.rwb" if wideband else "preview.raw"
            )
            wav_file = folder / "preview.wav"

            self.get_converter()(
                output_file=audio_file,
                **settings
            )

            subprocess.run(
                [
                    get_ffmpeg_exe(),
                    "-hide_banner",
                    "-loglevel", "error",
                    "-f", "s16le" if wideband else "mulaw",
                    "-ar", "16000" if wideband else "8000",
                    "-ac", "1",
                    "-i", str(audio_file),
                    "-c:a", "pcm_s16le",
                    "-y", str(wav_file)
                ],
                check=True,
                capture_output=True,
                creationflags=subprocess.CREATE_NO_WINDOW
            )

            with wave.open(str(wav_file), "rb") as audio:
                playback_ms = (
                    audio.getnframes() * 1000
                    + audio.getframerate() - 1
                ) // audio.getframerate()

            winsound.PlaySound(
                str(wav_file),
                winsound.SND_FILENAME | winsound.SND_ASYNC
            )

            self.status.configure(
                text="Playing ringtone preview",
                text_color="#65C18C"
            )

            self.preview_timer = self.after(
                playback_ms + 100,
                self.preview_finished
            )

        except Exception as error:
            self.stop_preview()
            messagebox.showerror("Preview Error", str(error))

    def preview_finished(self):
        self.preview_timer = None
        self.stop_preview()
        self.status.configure(
            text="Preview finished",
            text_color="#65C18C"
        )

    def stop_preview(self):
        if self.preview_timer is not None:
            self.after_cancel(self.preview_timer)
            self.preview_timer = None

        winsound.PlaySound(None, 0)

        folder = getattr(self, "preview_folder", None)
        if folder is not None:
            folder.cleanup()
            self.preview_folder = None

        if hasattr(self, "status"):
            self.status.configure(
                text="Ready",
                text_color="gray"
            )

    def convert(self):
        try:
            settings = self.get_settings()

            extension = "." + self.output_format.get().lower()

            output = filedialog.asksaveasfilename(
                title="Save Cisco ringtone",
                defaultextension=extension,
                initialfile=Path(
                    settings["input_file"]
                ).stem + extension,
                filetypes=[
                    (f"Cisco {self.output_format.get()} ringtone", "*" + extension)
                ]
            )

            if not output:
                return

            result = self.get_converter()(
                output_file=output,
                **settings
            )
            # Recording history must never invalidate a successful conversion.
            try:
                record_success(
                    settings["input_file"],
                    output,
                    self.output_format.get(),
                    duration=result.get("duration"),
                    size=result.get("size"),
                )
            except Exception as history_error:
                messagebox.showwarning(
                    "History Not Saved",
                    "The ringtone was converted successfully, but the "
                    "conversion history could not be saved.\n\n"
                    + str(history_error),
                )

            try:
                profile_result = validate_file(output, self.phone_profile_key.get())
                self.profile_note.configure(
                    text=get_profile(self.phone_profile_key.get()).description
                    + "\nFinished file: " + " ".join(profile_result.messages)
                )
            except (OSError, ValueError) as profile_error:
                self.profile_note.configure(
                    text="Profile validation unavailable: " + str(profile_error)
                )

            self.status.configure(
                text=f"Successfully converted: {result['filename']}",
                text_color="#65C18C"
            )

            messagebox.showinfo(
                "Conversion Successful",
                f"File: {result['filename']}\n"
                f"Samples: {result['samples']}\n"
                f"Duration: {result['duration']:.3f} seconds\n"
                f"Size: {result['size']} bytes\n\n"
                f"Saved to:\n{output}"
            )

        except Exception as error:
            self.status.configure(
                text="Conversion failed",
                text_color="#FF6666"
            )
            messagebox.showerror("Conversion Error", str(error))


if __name__ == "__main__":
    import ctypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    user32 = ctypes.WinDLL("user32", use_last_error=True)

    kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_bool, ctypes.c_wchar_p]
    kernel32.CreateMutexW.restype = ctypes.c_void_p
    kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
    kernel32.CloseHandle.restype = ctypes.c_bool

    user32.FindWindowW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p]
    user32.FindWindowW.restype = ctypes.c_void_p
    user32.IsIconic.argtypes = [ctypes.c_void_p]
    user32.IsIconic.restype = ctypes.c_bool
    user32.ShowWindowAsync.argtypes = [ctypes.c_void_p, ctypes.c_int]
    user32.ShowWindowAsync.restype = ctypes.c_bool
    user32.SetForegroundWindow.argtypes = [ctypes.c_void_p]
    user32.SetForegroundWindow.restype = ctypes.c_bool

    mutex = kernel32.CreateMutexW(None, False, "Local\\CiscoRingtoneConverter_SingleInstance_v1")
    if not mutex:
        raise ctypes.WinError(ctypes.get_last_error())

    already_running = ctypes.get_last_error() == 183  # ERROR_ALREADY_EXISTS

    try:
        if already_running:
            hwnd = user32.FindWindowW(None, "Cisco Ringtone Converter")
            if hwnd:
                if user32.IsIconic(hwnd):
                    user32.ShowWindowAsync(hwnd, 9)  # SW_RESTORE
                else:
                    user32.ShowWindowAsync(hwnd, 5)  # SW_SHOW
                user32.SetForegroundWindow(hwnd)
        else:
            app = RingtoneConverter()
            app.mainloop()
    finally:
        kernel32.CloseHandle(mutex)
