"""Conversion History window for Cisco Ringtone Converter v1.3.0.

UI only: reads local conversion history, never uploads or deletes audio.
"""
from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from tkinter import messagebox

import customtkinter as ctk

from conversion_history import clear_history, load_history, remove_entries
from history_file_delete import prepare_deletions, delete_prepared_files


class ConversionHistoryWindow(ctk.CTkToplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title("Conversion History")
        self.geometry("860x570")
        self.minsize(670, 430)
        if hasattr(master, '_set_child_window_icon'):
            master._set_child_window_icon(self)
            self.after(200, lambda: master._set_child_window_icon(self))
        self._all_entries: list[dict] = []
        self._selected_indices: set[int] = set()
        self._visible_indices: list[int] = []
        self._search_var = ctk.StringVar()
        self._filter_var = ctk.StringVar(value="All")
        self._search_var.trace_add("write", lambda *_: self._filter_changed())
        self._build_ui()
        self.refresh()
        self.after(150, self.lift)

    def _build_ui(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(18, 12))
        ctk.CTkLabel(header, text="Conversion History", font=ctk.CTkFont(size=23, weight="bold")).pack(side="left")
        ctk.CTkButton(header, text="Refresh", width=95, command=self.refresh).pack(side="right")

        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", padx=20, pady=(0, 10))
        ctk.CTkEntry(toolbar, textvariable=self._search_var, placeholder_text="Search filenames or paths...").pack(side="left", fill="x", expand=True, padx=(0, 12))
        ctk.CTkOptionMenu(toolbar, variable=self._filter_var, values=["All", "RAW", "RWB"], width=110, command=lambda _value: self._filter_changed()).pack(side="right")

        select_bar = ctk.CTkFrame(self, fg_color="transparent")
        select_bar.pack(fill="x", padx=25, pady=(0, 8))
        self.select_all_var = ctk.BooleanVar(value=False)
        self.select_all_checkbox = ctk.CTkCheckBox(
            select_bar, text="Select All (visible)", variable=self.select_all_var,
            command=self.toggle_select_all,
        )
        self.select_all_checkbox.pack(side="left")
        ctk.CTkButton(
            select_bar, text="Clear Selection", width=120,
            command=self.clear_selection,
        ).pack(side="right")

        self.list_frame = ctk.CTkScrollableFrame(self, label_text="Recent conversions")
        self.list_frame.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        details = ctk.CTkFrame(self)
        details.pack(fill="x", padx=20, pady=(0, 10))
        self.details_label = ctk.CTkLabel(details, text="Select a conversion to see its output location.", anchor="w", justify="left", wraplength=780)
        self.details_label.pack(fill="x", padx=12, pady=(9, 4))
        actions = ctk.CTkFrame(details, fg_color="transparent")
        actions.pack(fill="x", padx=12, pady=(0, 10))
        self.show_button = ctk.CTkButton(actions, text="Show in Folder", command=self.show_in_folder, state="disabled")
        self.show_button.pack(side="left", padx=(0, 8))
        self.remove_button = ctk.CTkButton(actions, text="Remove Selected", command=self.remove_selected, state="disabled", fg_color="#9b3434", hover_color="#792626")
        self.remove_button.pack(side="left", padx=(0, 8))
        self.delete_button = ctk.CTkButton(
            actions, text="Delete Audio Files", command=self.delete_audio_files,
            state="disabled", width=140, fg_color="#a02a2a", hover_color="#782020",
        )
        self.delete_button.pack(side="left")
        ctk.CTkButton(actions, text="Clear History", command=self.clear_all, width=125, fg_color="#9b3434", hover_color="#792626").pack(side="right")
        self.count_label = ctk.CTkLabel(self, text="", text_color="gray")
        self.count_label.pack(anchor="w", padx=22, pady=(0, 10))

    @staticmethod
    def _date_label(value):
        if not isinstance(value, str):
            return "Unknown date"
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone().strftime("%Y-%m-%d %I:%M %p")
        except (ValueError, OverflowError):
            return "Unknown date"

    def refresh(self):
        self._all_entries = load_history()
        self._selected_indices.clear()
        self._render_entries()

    def _filter_changed(self):
        # Avoid accidentally removing hidden records after changing filters.
        self._selected_indices.clear()
        self._render_entries()

    def toggle_select_all(self):
        if self.select_all_var.get():
            self._selected_indices.update(self._visible_indices)
        else:
            self._selected_indices.difference_update(self._visible_indices)
        self._render_entries()

    def clear_selection(self):
        self._selected_indices.clear()
        self._render_entries()

    def _toggle_entry(self, index: int):
        if index in self._selected_indices:
            self._selected_indices.remove(index)
        else:
            self._selected_indices.add(index)
        self._render_entries()

    @staticmethod
    def _entry_label(entry):
        source = str(entry.get("source_file", ""))
        output = str(entry.get("output_file", ""))
        return Path(output).name or Path(source).name or "Unnamed conversion"

    def _render_entries(self):
        if not hasattr(self, "list_frame"):
            return
        for child in self.list_frame.winfo_children():
            child.destroy()
        search = self._search_var.get().strip().casefold()
        fmt = self._filter_var.get()
        self._visible_indices = []
        for index, entry in enumerate(self._all_entries):
            if fmt != "All" and str(entry.get("output_format", "")).upper() != fmt:
                continue
            source = str(entry.get("source_file", ""))
            output = str(entry.get("output_file", ""))
            if search and search not in (source + " " + output).casefold():
                continue
            self._visible_indices.append(index)
            date = self._date_label(entry.get("converted_at"))
            output_format = entry.get("output_format", "?")
            exists = Path(output).is_file() if output else False
            line = f"{self._entry_label(entry)}   |   {output_format}   |   {date}"
            if not exists:
                line += "   |   File missing"

            row = ctk.CTkFrame(self.list_frame, fg_color="transparent")
            row.pack(fill="x", padx=5, pady=3)
            checkbox = ctk.CTkCheckBox(
                row, text="", width=28,
                command=lambda i=index: self._toggle_entry(i),
            )
            checkbox.pack(side="left", padx=(3, 5))
            if index in self._selected_indices:
                checkbox.select()
            ctk.CTkButton(
                row, text=line, anchor="w", height=38,
                fg_color=("#beddf0", "#24567b") if index in self._selected_indices else ("gray80", "gray24"),
                text_color=("black", "white"), hover_color=("gray70", "gray32"),
                command=lambda i=index: self._toggle_entry(i),
            ).pack(side="left", fill="x", expand=True)
        if not self._visible_indices:
            ctk.CTkLabel(self.list_frame, text="No matching conversions found.", text_color="gray").pack(pady=24)
        self.select_all_var.set(bool(self._visible_indices) and
                                all(i in self._selected_indices for i in self._visible_indices))
        self._update_details()
        self.count_label.configure(
            text=f"Showing {len(self._visible_indices)} of {len(self._all_entries)} saved conversions "
                 f"({len(self._selected_indices)} selected; maximum 500)."
        )

    def _update_details(self):
        selected = sorted(self._selected_indices)
        self.show_button.configure(state="normal" if len(selected) == 1 else "disabled")
        self.remove_button.configure(state="normal" if selected else "disabled")
        self.delete_button.configure(state="normal" if selected else "disabled")
        if not selected:
            self.details_label.configure(text="Select one or more conversions. Select one to see its output location.")
        elif len(selected) > 1:
            self.details_label.configure(text=f"{len(selected)} conversions selected. Remove Selected removes only history records.")
        else:
            entry = self._all_entries[selected[0]]
            self.details_label.configure(
                text=f"Source: {entry.get('source_file', 'Unknown')}\n"
                     f"Saved to: {entry.get('output_file', 'Unknown')}"
            )

    def show_in_folder(self):
        if len(self._selected_indices) != 1:
            return
        index = next(iter(self._selected_indices))
        output = self._all_entries[index].get("output_file")
        if not isinstance(output, str) or not output:
            messagebox.showwarning("File Not Found", "This history entry has no output location.", parent=self)
            return
        path = Path(output)
        if not path.is_file():
            messagebox.showwarning("File Not Found", f"This file was moved or deleted:\n{path}", parent=self)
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
        selected = sorted(self._selected_indices)
        if not selected:
            return
        count = len(selected)
        label = self._entry_label(self._all_entries[selected[0]]) if count == 1 else f"{count} entries"
        if not messagebox.askyesno(
            "Remove History Entries",
            f"Remove {label} from conversion history?\n\nThe audio files will not be deleted.",
            parent=self,
        ):
            return
        try:
            remove_entries(selected)
        except (OSError, ValueError, IndexError) as error:
            messagebox.showerror("History Error", str(error), parent=self)
            return
        self.refresh()

    def delete_audio_files(self):
        """Permanently delete verified converted outputs only, after four warnings."""
        selected = sorted(self._selected_indices)
        if not selected:
            return
        if len(selected) > 10:
            messagebox.showwarning(
                "Too Many Files",
                "For safety, delete at most 10 converted files at a time.", parent=self,
            )
            return

        try:
            targets = prepare_deletions(
                [self._all_entries[i] for i in selected], self._all_entries,
            )
        except (OSError, ValueError) as error:
            messagebox.showerror("Deletion Blocked", str(error), parent=self)
            return

        if not targets:
            messagebox.showinfo("Nothing to Delete", "No output files were selected.", parent=self)
            return

        file_list = "\n".join(str(item.path) for item in targets)
        steps = (
            ("Warning 1 of 4", "WARNING: These converted audio files will be permanently deleted:\n\n" + file_list),
            ("Warning 2 of 4", "These files will not be sent to the Recycle Bin or Trash.\nRecovery is not guaranteed. Continue?"),
            ("Warning 3 of 4", "Are you absolutely sure? This action cannot be undone within Cisco Ringtone Converter."),
            ("Warning 4 of 4 — Last Chance", "LAST CHANCE: Permanently delete the " + str(len(targets)) + " selected audio file(s)?\n\nYes = Delete permanently   No = Cancel"),
        )
        for title, message in steps:
            if not messagebox.askyesno(title, message, parent=self, default="no", icon="warning"):
                return

        deleted, errors = delete_prepared_files(targets)
        # Keep history entries: they will display as File missing and may be removed separately.
        self.refresh()
        if errors:
            detail = "\n".join(errors[:10])
            messagebox.showwarning(
                "Deletion Results",
                f"Deleted {len(deleted)} file(s).\n\nCould not delete {len(errors)} file(s):\n{detail}",
                parent=self,
            )
        else:
            messagebox.showinfo(
                "Deletion Complete",
                f"Permanently deleted {len(deleted)} converted audio file(s).\n"
                "The original source files were not deleted. History remains available.",
                parent=self,
            )

    def clear_all(self):
        if not self._all_entries:
            return
        if not messagebox.askyesno("Clear Conversion History", "Remove all saved conversion history?\n\nYour audio files will not be deleted.", parent=self):
            return
        try:
            clear_history()
        except OSError as error:
            messagebox.showerror("History Error", str(error), parent=self)
            return
        self.refresh()


def open_conversion_history(master):
    """Create a modeless history window attached to the main application."""
    return ConversionHistoryWindow(master)
