import customtkinter as ctk
from tkinter import filedialog, messagebox
from pathlib import Path
import subprocess
import tempfile
import winsound
import wave

from converter import convert_to_raw, convert_to_rwb


ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class RingtoneConverter(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.title("Cisco Ringtone Converter")
        self.geometry("720x800")
        self.minsize(680, 800)

        self.source_file = None
        self.preview_audio = None

        self.start_time = ctk.StringVar(value="0.00")
        self.duration = ctk.StringVar(value="2.01")
        self.volume = ctk.DoubleVar(value=100)

        self.output_format = ctk.StringVar(value="RAW")
        self.build_interface()

    def build_interface(self):

        ctk.CTkLabel(
            self,
            text="Cisco Ringtone Converter",
            font=ctk.CTkFont(size=30, weight="bold")
        ).pack(pady=(25, 5))

        ctk.CTkLabel(
            self,
            text="Convert audio into Cisco Enterprise ringtones",
            text_color="gray"
        ).pack(pady=(0, 20))

        panel = ctk.CTkFrame(self, corner_radius=12)
        panel.pack(fill="both", expand=True, padx=25, pady=10)

        ctk.CTkLabel(
            panel,
            text="Source audio file",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(anchor="w", padx=20, pady=(20, 8))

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

        ctk.CTkLabel(trim, text="Duration (seconds)").grid(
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
                "8-bit  |  Maximum 2.01 seconds"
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

        self.status = ctk.CTkLabel(
            panel,
            text="Ready",
            text_color="gray",
            wraplength=580
        )
        self.status.pack(pady=(5, 15))

        ctk.CTkLabel(
            self,
            text="Cisco Enterprise Phone Features and Shortcuts | v1.1.0",
            text_color="gray",
            font=ctk.CTkFont(size=12)
        ).pack(pady=12)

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

    def get_settings(self):
        source = self.file_entry.get().strip()

        if not source:
            raise ValueError("Please select an audio file.")

        return {
            "input_file": source,
            "start_time": float(self.start_time.get()),
            "duration": float(self.duration.get()),
            "volume": self.volume.get()
        }

    def update_format(self, value):
        self.stop_preview()

        if value == "RWB":
            self.duration.set("9.99")
            self.specs_title.configure(
                text="Cisco RWB Output Format"
            )
            self.specs_text.configure(
                text="16,000 Hz  |  Signed PCM  |  Mono\n"
                     "16-bit  |  Maximum 9.99 seconds"
            )
        else:
            self.duration.set("2.01")
            self.specs_title.configure(
                text="Cisco RAW Output Format"
            )
            self.specs_text.configure(
                text="8,000 Hz  |  G.711 mu-law  |  Mono\n"
                     "8-bit  |  Maximum 2.01 seconds"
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
            import imageio_ffmpeg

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
                    imageio_ffmpeg.get_ffmpeg_exe(),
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

            winsound.PlaySound(
                str(wav_file),
                winsound.SND_FILENAME | winsound.SND_ASYNC
            )

            self.status.configure(
                text="Playing ringtone preview",
                text_color="#65C18C"
            )

        except Exception as error:
            self.stop_preview()
            messagebox.showerror("Preview Error", str(error))

    def stop_preview(self):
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
    app = RingtoneConverter()
    app.mainloop()