"""Advanced Waveform Editor (v1.3.0) - first development stage.

Adds zoom, horizontal navigation, and selection undo/redo to the existing
waveform editor without modifying waveform_editor.py or source audio files.
Adds playback, looping and adjustable fade effects for selections.
"""
from __future__ import annotations

import tkinter as tk
from tkinter import messagebox

from advanced_selection_playback import SelectionPreview
from audio_fades import validate_fades

import customtkinter as ctk
from waveform_editor import WaveformWindow


class AdvancedWaveformWindow(WaveformWindow):
    """Separate advanced editor; preserves standard selection and Apply logic."""

    MAX_ZOOM = 16

    def __init__(self, parent):
        # Initialize before the superclass can start decoding or drawing.
        self._zoom = 1
        self._view_start = 0.0
        self._undo = []
        self._redo = []
        self._gesture_before = None
        self._fade_in = 0.0
        self._fade_out = 0.0
        self._selection_preview = None
        self._preview_timer = None
        self._loop_preview = False
        super().__init__(parent)
        self.title("Advanced Waveform Editor")
        # The base constructor exits early when no source is selected.
        if not hasattr(self, "canvas"):
            return
        self.geometry("1000x600")
        self.minsize(780, 520)
        frame = self.canvas.master
        toolbar = ctk.CTkFrame(frame, fg_color="transparent")
        toolbar.pack(fill="x", padx=14, pady=(1, 4), before=self.canvas)
        self.zoom_out_button = ctk.CTkButton(
            toolbar, text="Zoom -", width=80, command=lambda: self._change_zoom(False)
        )
        self.zoom_out_button.pack(side="left", padx=(0, 5))
        self.zoom_in_button = ctk.CTkButton(
            toolbar, text="Zoom +", width=80, command=lambda: self._change_zoom(True)
        )
        self.zoom_in_button.pack(side="left", padx=(0, 5))
        self.zoom_label = ctk.CTkLabel(toolbar, text="1x", width=36)
        self.zoom_label.pack(side="left", padx=(0, 10))
        ctk.CTkButton(toolbar, text="<", width=35, command=lambda: self._pan(-1)).pack(side="left", padx=2)
        ctk.CTkButton(toolbar, text=">", width=35, command=lambda: self._pan(1)).pack(side="left", padx=2)
        ctk.CTkButton(toolbar, text="Reset View", width=95, command=self._reset_view).pack(side="left", padx=(5, 0))
        self.redo_button = ctk.CTkButton(toolbar, text="Redo", width=70, command=self._redo_selection)
        self.redo_button.pack(side="right")
        self.undo_button = ctk.CTkButton(toolbar, text="Undo", width=70, command=self._undo_selection)
        self.undo_button.pack(side="right", padx=(0, 5))
        audio_row = ctk.CTkFrame(frame, fg_color="transparent")
        audio_row.pack(fill="x", padx=14, pady=(0, 5), before=self.canvas)
        self.play_selection_btn = ctk.CTkButton(
            audio_row, text="Play Selection", width=120,
            command=lambda: self._play_selection(loop=False))
        self.play_selection_btn.pack(side="left", padx=(0, 6))
        self.loop_selection_btn = ctk.CTkButton(
            audio_row, text="Loop Selection", width=120,
            command=lambda: self._play_selection(loop=True))
        self.loop_selection_btn.pack(side="left", padx=(0, 6))
        self.stop_selection_btn = ctk.CTkButton(
            audio_row, text="Stop", width=70, state="disabled",
            command=self._stop_selection, fg_color="#555555")
        self.stop_selection_btn.pack(side="left")
        self.playback_status = ctk.CTkLabel(
            audio_row, text="Preview stopped", text_color="gray")
        self.playback_status.pack(side="left", padx=(12, 0))
        self._selection_preview = SelectionPreview()
        fades = ctk.CTkFrame(frame, fg_color="transparent")
        fades.pack(fill="x", padx=14, pady=(0, 6), before=self.canvas)
        self.fade_in_label = ctk.CTkLabel(fades, text="Fade In: 0.0 s", width=110)
        self.fade_in_label.pack(side="left")
        self.fade_in_slider = ctk.CTkSlider(
            fades, from_=0, to=3, number_of_steps=30,
            command=lambda value: self._change_fade("in", value))
        self.fade_in_slider.pack(side="left", fill="x", expand=True, padx=(3, 12))
        self.fade_out_label = ctk.CTkLabel(fades, text="Fade Out: 0.0 s", width=115)
        self.fade_out_label.pack(side="left")
        self.fade_out_slider = ctk.CTkSlider(
            fades, from_=0, to=3, number_of_steps=30,
            command=lambda value: self._change_fade("out", value))
        self.fade_out_slider.pack(side="left", fill="x", expand=True, padx=(3, 0))
        # Setting sliders can invoke callbacks; their stored values already default to zero.
        self.fade_in_slider.set(0)
        self.fade_out_slider.set(0)
        self._update_toolbar()
        self.bind("<Control-z>", lambda _: self._undo_selection())
        self.bind("<Control-y>", lambda _: self._redo_selection())
        self.hint.configure(
            text="Zoom and pan to inspect audio | Drag handles to trim | Ctrl+Z undo | Ctrl+Y redo"
        )

    def _snapshot(self):
        return (self.start, self.end, self._fade_in, self._fade_out)

    def _restore_state(self, state):
        self._stop_selection()
        self.start, self.end, self._fade_in, self._fade_out = state
        if hasattr(self, "fade_in_slider"):
            self.fade_in_slider.set(self._fade_in)
            self.fade_out_slider.set(self._fade_out)
            self.fade_in_label.configure(text=f"Fade In: {self._fade_in:.1f} s")
            self.fade_out_label.configure(text=f"Fade Out: {self._fade_out:.1f} s")
        self._update_display()

    def _change_fade(self, which, value):
        if not hasattr(self, "fade_in_label") or not hasattr(self, "fade_out_label"):
            return
        rounded = round(float(value), 1)
        previous = self._snapshot()
        if which == "in":
            self._fade_in = rounded
        else:
            self._fade_out = rounded
        if self._snapshot() != previous:
            self._stop_selection()
            self._remember(previous)
        self.fade_in_label.configure(text=f"Fade In: {self._fade_in:.1f} s")
        self.fade_out_label.configure(text=f"Fade Out: {self._fade_out:.1f} s")

    def _span(self):
        return self.length / self._zoom if self.length else 0.0

    def _clamp_view(self):
        self._view_start = max(0.0, min(self._view_start, max(0.0, self.length - self._span())))

    def _x_at(self, time_value):
        # Works even before the Advanced toolbar exists.
        return (time_value - self._view_start) / max(self._span(), 0.001) * max(1, self.canvas.winfo_width())

    def _time_at(self, x):
        width = max(1, self.canvas.winfo_width())
        return max(0.0, min(self.length, self._view_start + max(0.0, min(1.0, x / width)) * self._span()))

    def _finish_load(self, length, peaks):
        super()._finish_load(length, peaks)
        self._view_start = 0.0
        self._update_display()

    def _change_zoom(self, increase):
        if self.length <= 0:
            return
        center = self._view_start + self._span() / 2
        self._zoom = min(self.MAX_ZOOM, self._zoom * 2) if increase else max(1, self._zoom // 2)
        self._view_start = center - self._span() / 2
        self._clamp_view()
        self._update_display()

    def _pan(self, direction):
        if self.length <= 0:
            return
        self._view_start += direction * self._span() * 0.5
        self._clamp_view()
        self._update_display()

    def _reset_view(self):
        self._zoom = 1
        self._view_start = 0.0
        self._update_display()

    def _remember(self, before):
        after = self._snapshot()
        if after != before:
            self._undo.append(before)
            if len(self._undo) > 100:
                self._undo.pop(0)
            self._redo.clear()
        self._update_toolbar()

    def _on_down(self, event):
        self._stop_selection()
        self._gesture_before = self._snapshot()
        super()._on_down(event)

    def _on_up(self, event):
        before = self._gesture_before
        super()._on_up(event)
        self._gesture_before = None
        if before is not None:
            self._remember(before)

    def _select_all(self):
        before = self._snapshot()
        super()._select_all()
        self._remember(before)

    def _undo_selection(self):
        if not self._undo:
            return
        self._redo.append(self._snapshot())
        self._restore_state(self._undo.pop())

    def _redo_selection(self):
        if not self._redo:
            return
        self._undo.append(self._snapshot())
        self._restore_state(self._redo.pop())

    def _update_toolbar(self):
        if hasattr(self, "zoom_label"):
            self.zoom_label.configure(text=f"{self._zoom}x")
            self.zoom_in_button.configure(state="normal" if self._zoom < self.MAX_ZOOM else "disabled")
            self.zoom_out_button.configure(state="normal" if self._zoom > 1 else "disabled")
            self.undo_button.configure(state="normal" if self._undo else "disabled")
            self.redo_button.configure(state="normal" if self._redo else "disabled")

    def _update_display(self):
        if not self.peaks:
            return
        self._clamp_view()
        super()._update_display()
        for label, value in zip(self.ticks, (
            self._view_start, self._view_start + self._span() / 2,
            self._view_start + self._span(),
        )):
            minute, second = divmod(int(value), 60)
            label.configure(text=f"{minute}:{second:02d}")
        self._update_toolbar()

    def _redraw(self):
        if not hasattr(self, "canvas") or not self.peaks or self.length <= 0:
            return
        canvas = self.canvas
        canvas.delete("all")
        w, h = max(1, canvas.winfo_width()), max(1, canvas.winfo_height())
        middle = h / 2
        x1, x2 = self._x_at(self.start), self._x_at(self.end)
        canvas.create_line(0, middle, w, middle, fill="#4b5e70")
        canvas.create_rectangle(max(0, x1), 0, min(w, x2), h, fill="#214661", outline="") if x2 >= 0 and x1 <= w else None
        # Source envelope contains 700 bins; render only bins in the visible time range.
        count = len(self.peaks)
        first = max(0, int(self._view_start / self.length * count) - 1)
        last = min(count, int((self._view_start + self._span()) / self.length * count) + 2)
        for i in range(first, last):
            x = self._x_at(i / max(1, count - 1) * self.length)
            if not 0 <= x <= w:
                continue
            amplitude = self.peaks[i]
            height = max(1.0, amplitude * (middle - 12))
            canvas.create_line(x, middle-height, x, middle+height,
                               fill="#8cd3ff" if x1 <= x <= x2 else "#597c9d", width=1)
        for x in (x1, x2):
            if 0 <= x <= w:
                canvas.create_line(x, 0, x, h, fill="#8bd9ff", width=3)
                canvas.create_rectangle(x-6, middle-22, x+6, middle+22,
                                        fill="#a4e0ff", outline="#d8f3ff", width=1)
                canvas.create_line(x-2, middle-10, x-2, middle+10, fill="#467497")
                canvas.create_line(x+2, middle-10, x+2, middle+10, fill="#467497")


    def _play_selection(self, loop=False):
        if not self.peaks or self.end - self.start < self.MIN_SELECTION:
            messagebox.showwarning("Choose a Selection", "Select a valid audio range first.", parent=self)
            return
        self._stop_selection()
        self._loop_preview = bool(loop)
        try:
            # Previews use a temporary WAV; source and exported ringtones are unchanged.
            # The preview helper limits playback to 30 seconds.
            preview_length = min(30.0, self.end - self.start)
            validate_fades(self._fade_in, self._fade_out, preview_length)
            duration = self._selection_preview.play_range(
                self.source, self.start, self.end, self._fade_in, self._fade_out)
        except Exception as error:
            self._loop_preview = False
            self.playback_status.configure(text="Preview failed", text_color="#FF6666")
            messagebox.showerror("Selection Preview Error", str(error), parent=self)
            return
        self.stop_selection_btn.configure(state="normal")
        suffix = " (first 30 s)" if self.end - self.start > 30 else ""
        self.playback_status.configure(
            text=("Looping" if loop else "Playing") + suffix, text_color="#65C18C")
        self._preview_timer = self.after(
            max(100, int(duration * 1000) + 120), self._preview_finished)

    def _preview_finished(self):
        self._preview_timer = None
        if self._loop_preview and self._alive and self.winfo_exists():
            self._play_selection(loop=True)
        else:
            self._stop_selection()

    def _stop_selection(self):
        self._loop_preview = False
        timer = self._preview_timer
        self._preview_timer = None
        if timer is not None:
            try:
                self.after_cancel(timer)
            except tk.TclError:
                pass
        if self._selection_preview is not None:
            self._selection_preview.stop()
        if hasattr(self, "stop_selection_btn"):
            self.stop_selection_btn.configure(state="disabled")
        if hasattr(self, "playback_status"):
            self.playback_status.configure(text="Preview stopped", text_color="gray")

    def _apply(self):
        if self.end - self.start < self.MIN_SELECTION:
            messagebox.showwarning("Select a range", "Select a non-empty audio section first.", parent=self)
            return
        try:
            validate_fades(self._fade_in, self._fade_out, self.end - self.start)
        except ValueError as error:
            messagebox.showwarning("Fade Settings", str(error), parent=self)
            return
        self._stop_selection()
        self.parent_app.advanced_fade_in = self._fade_in
        self.parent_app.advanced_fade_out = self._fade_out
        self.parent_app.advanced_fade_source = str(self.source.resolve())
        super()._apply()

    def _close(self):
        self._stop_selection()
        super()._close()


def open_advanced_waveform_editor(parent):
    """Open one Advanced window; never replace the Standard editor."""
    current = getattr(parent, "advanced_waveform_window", None)
    if current is not None and current.winfo_exists():
        current.lift()
        current.focus_force()
        return
    parent.advanced_waveform_window = AdvancedWaveformWindow(parent)
