"""Ringtone Library window for Cisco Ringtone Converter v1.3.0.

Local file references only. Does not copy, upload, or delete audio files.
"""
from __future__ import annotations

import subprocess
import sys
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from ringtone_preview import RingtonePreview
from ringtone_zip_export import export_ringtone_zip

from ringtone_library import (
    add_ringtone,
    clear_library,
    load_library,
    remove_ringtone,
    ringtone_exists,
)


class RingtoneLibraryWindow(ctk.CTkToplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title("Ringtone Library")
        self.geometry("900x610")
        self.minsize(720, 480)
        if hasattr(master, "_set_child_window_icon"):
            master._set_child_window_icon(self)
            self.after(200, lambda: master._set_child_window_icon(self))
        self._preview = RingtonePreview()
        self._preview_after_id = None
        self.protocol("WM_DELETE_WINDOW", self._close_window)
        self._items: list[dict] = []
        self._selected_index: int | None = None
        self._export_indices: set[int] = set()
        self._visible_indices: list[int] = []
        self._select_all_var = ctk.BooleanVar(value=False)
        self._search_var = ctk.StringVar()
        self._format_var = ctk.StringVar(value="All")
        self._search_var.trace_add("write", lambda *_: self.clear_export_selection())
        self._build_ui()
        self.refresh()
        self.after(150, self.lift)

    def _build_ui(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(18, 12))
        ctk.CTkLabel(
            header, text="Ringtone Library",
            font=ctk.CTkFont(size=23, weight="bold"),
        ).pack(side="left")
        ctk.CTkButton(
            header, text="Import RAW / RWB", width=160, command=self.import_files,
        ).pack(side="right", padx=(8, 0))
        ctk.CTkButton(
            header, text="Refresh", width=90, command=self.refresh,
        ).pack(side="right")

        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", padx=20, pady=(0, 10))
        ctk.CTkEntry(
            toolbar, textvariable=self._search_var,
            placeholder_text="Search ringtone names or paths...",
        ).pack(side="left", fill="x", expand=True, padx=(0, 12))
        ctk.CTkOptionMenu(
            toolbar, variable=self._format_var,
            values=["All", "RAW", "RWB"], width=110,
            command=lambda _value: self.clear_export_selection(),
        ).pack(side="right")

        export_bar = ctk.CTkFrame(self, fg_color="transparent")
        export_bar.pack(fill="x", padx=22, pady=(0, 8))
        ctk.CTkCheckBox(
            export_bar, text="Select All (visible)", variable=self._select_all_var,
            command=self.toggle_export_all,
        ).pack(side="left")
        self.export_button = ctk.CTkButton(
            export_bar, text="Export ZIP Package", width=160,
            command=self.export_selected_zip, state="disabled",
        )
        self.export_button.pack(side="right")
        ctk.CTkButton(
            export_bar, text="Clear Selection", width=120,
            command=self.clear_export_selection,
        ).pack(side="right", padx=(0, 8))

        self.list_frame = ctk.CTkScrollableFrame(self, label_text="Saved ringtones")
        self.list_frame.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        details = ctk.CTkFrame(self)
        details.pack(fill="x", padx=20, pady=(0, 10))
        self.details_label = ctk.CTkLabel(
            details, text="Select a ringtone to see its location.",
            anchor="w", justify="left", wraplength=810,
        )
        self.details_label.pack(fill="x", padx=12, pady=(9, 4))
        self.preview_status = ctk.CTkLabel(details, text="Preview stopped", text_color="gray", anchor="w")
        self.preview_status.pack(fill="x", padx=12, pady=(0, 4))
        actions = ctk.CTkFrame(details, fg_color="transparent")
        actions.pack(fill="x", padx=12, pady=(0, 10))
        self.folder_button = ctk.CTkButton(
            actions, text="Show in Folder", command=self.show_in_folder,
            state="disabled",
        )
        self.folder_button.pack(side="left", padx=(0, 8))
        self.play_button = ctk.CTkButton(
            actions, text="Play Ringtone", width=115, command=self.play_selected, state="disabled"
        )
        self.play_button.pack(side="left", padx=(0, 8))
        self.stop_button = ctk.CTkButton(
            actions, text="Stop", width=65, command=self.stop_preview, state="disabled",
            fg_color="#555555"
        )
        self.stop_button.pack(side="left", padx=(0, 8))
        self.remove_button = ctk.CTkButton(
            actions, text="Remove from Library", command=self.remove_selected,
            state="disabled", fg_color="#9b3434", hover_color="#792626",
        )
        self.remove_button.pack(side="left")
        ctk.CTkButton(
            actions, text="Clear Library", command=self.clear_all, width=125,
            fg_color="#9b3434", hover_color="#792626",
        ).pack(side="right")
        self.count_label = ctk.CTkLabel(self, text="", text_color="gray")
        self.count_label.pack(anchor="w", padx=22, pady=(0, 10))

    @staticmethod
    def _display_date(value):
        if not isinstance(value, str):
            return "Unknown date"
        try:
            return datetime.fromisoformat(
                value.replace("Z", "+00:00")
            ).astimezone().strftime("%Y-%m-%d %I:%M %p")
        except (ValueError, OverflowError):
            return "Unknown date"

    def refresh(self):
        self._items = load_library()
        self._selected_index = None
        self._export_indices.clear()
        self._render()

    def _render(self):
        if not hasattr(self, "list_frame"):
            return
        for child in self.list_frame.winfo_children():
            child.destroy()
        query = self._search_var.get().strip().casefold()
        selected_format = self._format_var.get()
        self._visible_indices = []
        selected_is_visible = False
        for index, item in enumerate(self._items):
            fmt = str(item.get("format", "")).upper()
            if selected_format != "All" and fmt != selected_format:
                continue
            path = str(item.get("path", ""))
            name = str(item.get("name", Path(path).name))
            if query and query not in (name + " " + path).casefold():
                continue
            self._visible_indices.append(index)
            selected_is_visible |= index == self._selected_index
            missing = not ringtone_exists(item)
            label = f"{name}   |   {fmt}   |   {self._display_date(item.get('added_at'))}"
            if missing:
                label += "   |   File missing"
            row = ctk.CTkFrame(self.list_frame, fg_color="transparent")
            row.pack(fill="x", padx=5, pady=3)
            checkbox = ctk.CTkCheckBox(
                row, text="", width=28,
                command=lambda i=index: self.toggle_export_entry(i),
            )
            checkbox.pack(side="left", padx=(3, 5))
            if index in self._export_indices:
                checkbox.select()
            ctk.CTkButton(
                row, text=label, anchor="w", height=38,
                fg_color=("#beddf0", "#24567b") if index == self._selected_index
                else ("gray80", "gray24"),
                text_color=("black", "white"),
                hover_color=("gray70", "gray32"),
                command=lambda i=index: self._select(i),
            ).pack(side="left", fill="x", expand=True)
        if not selected_is_visible:
            self._selected_index = None
        if not self._visible_indices:
            ctk.CTkLabel(
                self.list_frame, text="No matching ringtones found.", text_color="gray",
            ).pack(pady=24)
        self._select_all_var.set(bool(self._visible_indices) and all(
            i in self._export_indices for i in self._visible_indices
        ))
        self.export_button.configure(state="normal" if self._export_indices else "disabled")
        self._update_details()
        self.count_label.configure(
            text=f"Showing {len(self._visible_indices)} of {len(self._items)} saved ringtones "
                 f"({len(self._export_indices)} selected for ZIP). Files are referenced, not copied."
        )

    def toggle_export_entry(self, index):
        if index in self._export_indices:
            self._export_indices.remove(index)
        else:
            self._export_indices.add(index)
        self._render()

    def toggle_export_all(self):
        if self._select_all_var.get():
            self._export_indices.update(self._visible_indices)
        else:
            self._export_indices.difference_update(self._visible_indices)
        self._render()

    def clear_export_selection(self):
        self._export_indices.clear()
        self._render()

    def export_selected_zip(self):
        selected = sorted(i for i in self._export_indices if 0 <= i < len(self._items))
        if not selected:
            return
        paths = [str(self._items[i].get("path", "")) for i in selected]
        if any(not path or not Path(path).is_file() for path in paths):
            messagebox.showwarning(
                "Missing Ringtone", "One or more selected ringtones are missing. "
                "Locate or remove them before exporting.", parent=self,
            )
            return
        destination = filedialog.asksaveasfilename(
            parent=self, title="Export Cisco ringtone ZIP package",
            defaultextension=".zip", initialfile="Cisco-Ringtones.zip",
            filetypes=[("ZIP archive", "*.zip")],
        )
        if not destination:
            return
        try:
            result = export_ringtone_zip(paths, destination)
        except (OSError, ValueError) as error:
            messagebox.showerror("ZIP Export Error", str(error), parent=self)
            return
        messagebox.showinfo(
            "ZIP Package Created",
            f"Exported {result['ringtones']} ringtone(s) with matching Ringlist XML.\n\n"
            f"Saved to:\n{result['path']}", parent=self,
        )

    def _select(self, index):
        self._selected_index = index
        self._render()

    def _update_details(self):
        index = self._selected_index
        valid = index is not None and 0 <= index < len(self._items)
        self.remove_button.configure(state="normal" if valid else "disabled")
        self.play_button.configure(
            state="normal" if valid and ringtone_exists(self._items[index]) else "disabled"
        )
        self.folder_button.configure(
            state="normal" if valid and ringtone_exists(self._items[index]) else "disabled"
        )
        if not valid:
            self.details_label.configure(text="Select a ringtone to see its location.")
            return
        item = self._items[index]
        path = str(item.get("path", ""))
        availability = "Available" if ringtone_exists(item) else "File missing"
        self.details_label.configure(text=f"Location: {path}\nStatus: {availability}")

    def play_selected(self):
        index = self._selected_index
        if index is None or index < 0 or index >= len(self._items):
            return
        item = self._items[index]
        if not ringtone_exists(item):
            messagebox.showwarning("File Missing", "This ringtone is no longer available.", parent=self)
            self.refresh()
            return
        self.stop_preview()
        try:
            duration = self._preview.play(item["path"])
        except Exception as error:
            self.preview_status.configure(text="Preview failed", text_color="#FF6666")
            messagebox.showerror("Ringtone Preview Error", str(error), parent=self)
            return
        self.preview_status.configure(text=f"Playing: {item.get('name', 'ringtone')}", text_color="#65C18C")
        self.stop_button.configure(state="normal")
        self._preview_after_id = self.after(int(duration * 1000) + 150, self.stop_preview)

    def stop_preview(self):
        if self._preview_after_id is not None:
            self.after_cancel(self._preview_after_id)
            self._preview_after_id = None
        self._preview.stop()
        self.stop_button.configure(state="disabled")
        self.preview_status.configure(text="Preview stopped", text_color="gray")

    def _close_window(self):
        self.stop_preview()
        self.destroy()

    def import_files(self):
        names = filedialog.askopenfilenames(
            parent=self, title="Import existing Cisco ringtones",
            filetypes=[("Cisco ringtone files", "*.raw *.rwb"), ("All files", "*.*")],
        )
        if not names:
            return
        imported = 0
        errors = []
        for name in names:
            try:
                add_ringtone(name)
                imported += 1
            except (OSError, ValueError) as error:
                errors.append(f"{Path(name).name}: {error}")
        self.refresh()
        result = f"Added {imported} ringtone(s) to the library."
        if errors:
            result += "\n\nSkipped:\n" + "\n".join(errors[:12])
            if len(errors) > 12:
                result += f"\n... and {len(errors) - 12} more"
            messagebox.showwarning("Import Results", result, parent=self)
        else:
            messagebox.showinfo("Import Complete", result, parent=self)

    def show_in_folder(self):
        index = self._selected_index
        if index is None:
            return
        path = Path(str(self._items[index].get("path", "")))
        if not path.is_file():
            messagebox.showwarning(
                "File Missing", f"This ringtone was moved or deleted:\n{path}", parent=self,
            )
            self.refresh()
            return
        try:
            if sys.platform == "win32":
                subprocess.Popen(["explorer.exe", "/select,", str(path)])
            elif sys.platform == "darwin":
                subprocess.Popen(["open", "-R", str(path)])
            else:
                subprocess.Popen(["xdg-open", str(path.parent)])
        except OSError as error:
            messagebox.showerror("Cannot Open Folder", str(error), parent=self)

    def remove_selected(self):
        index = self._selected_index
        if index is None:
            return
        name = str(self._items[index].get("name", "this ringtone"))
        if not messagebox.askyesno(
            "Remove Ringtone Reference",
            f"Remove '{name}' from the library?\n\nThe audio file will NOT be deleted.",
            parent=self, default="no",
        ):
            return
        try:
            remove_ringtone(index)
        except (OSError, IndexError, ValueError) as error:
            messagebox.showerror("Library Error", str(error), parent=self)
            return
        self.refresh()

    def clear_all(self):
        if not self._items:
            return
        if not messagebox.askyesno(
            "Clear Ringtone Library",
            "Remove all ringtone references from the library?\n\n"
            "Your audio files will NOT be deleted.",
            parent=self, default="no",
        ):
            return
        try:
            clear_library()
        except OSError as error:
            messagebox.showerror("Library Error", str(error), parent=self)
            return
        self.refresh()


def open_ringtone_library(master):
    """Open a Ringtone Library window attached to the main application."""
    return RingtoneLibraryWindow(master)
