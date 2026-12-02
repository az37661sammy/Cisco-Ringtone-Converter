"""Visual waveform selector for Cisco Ringtone Converter v1.2.0.

Waveform is decoded with the application's bundled FFmpeg. The preview graph is
limited to the first ten minutes to avoid exhausting memory on large files.
"""
from array import array
from pathlib import Path
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk

MAX_WAVEFORM_SECONDS = 600
SAMPLE_RATE = 8000


def _set_icon(window):
    base = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent))
    icon = base / 'assets' / 'app.ico'
    if icon.is_file():
        try:
            window.iconbitmap(str(icon))
            window.after(200, lambda: window.winfo_exists() and window.iconbitmap(str(icon)))
        except Exception:
            pass


def _get_ffmpeg():
    from converter import get_ffmpeg_exe
    return str(get_ffmpeg_exe())


def _decode_waveform(path):
    """Decode up to 10 minutes of mono 8-kHz PCM in a worker thread."""
    command = [
        _get_ffmpeg(), '-nostdin', '-hide_banner', '-loglevel', 'error',
        '-i', str(path), '-map', '0:a:0', '-vn', '-t', str(MAX_WAVEFORM_SECONDS),
        '-ac', '1', '-ar', str(SAMPLE_RATE), '-f', 's16le', 'pipe:1',
    ]
    process = subprocess.run(command, capture_output=True, timeout=100,
                             creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if process.returncode != 0:
        raise ValueError(process.stderr.decode('utf-8', 'replace').strip() or 'FFmpeg could not read the audio.')
    pcm = array('h')
    pcm.frombytes(process.stdout[:len(process.stdout) // 2 * 2])
    if sys.byteorder != 'little':
        pcm.byteswap()
    if not pcm:
        raise ValueError('This file contains no decodable audio.')
    length = len(pcm) / SAMPLE_RATE
    # Downsample to a small number of positive peaks, preserving the envelope.
    bins = 700
    peaks = []
    for b in range(bins):
        a = len(pcm) * b // bins
        z = min(len(pcm), max(a + 1, len(pcm) * (b + 1) // bins))
        section = pcm[a:z]
        peaks.append(max(abs(v) for v in section) / 32768 if section else 0)
    return length, peaks


class WaveformWindow(ctk.CTkToplevel):
    """Waveform selection with adjustable edge handles and movable highlight."""

    MIN_SELECTION = 0.02
    HANDLE_TOLERANCE = 13

    def __init__(self, parent):
        super().__init__(parent)
        self.parent_app = parent
        self.title('Visual Waveform Editor')
        self.geometry('900x510')
        self.minsize(690, 440)
        self.transient(parent)
        _set_icon(self)
        self.length = 0.0
        self.peaks = []
        self.start = 0.0
        self.end = 0.0
        self.drag = None
        self._alive = True
        self.protocol('WM_DELETE_WINDOW', self._close)

        source = parent.file_entry.get().strip()
        if not source or not Path(source).is_file():
            self.after(50, lambda: (messagebox.showwarning(
                'Choose an audio file',
                'Select an audio file in the main converter first.', parent=self),
                self._close()))
            return
        self.source = Path(source)

        frame = ctk.CTkFrame(self)
        frame.pack(fill='both', expand=True, padx=16, pady=16)
        ctk.CTkLabel(frame, text='Visual Waveform Editor',
                     font=ctk.CTkFont(size=22, weight='bold')).pack(pady=(12, 2))
        ctk.CTkLabel(frame, text=self.source.name, text_color='gray').pack(pady=(0, 4))
        self.info = ctk.CTkLabel(frame, text='Loading waveform from audio file...')
        self.info.pack(pady=(0, 8))
        self.canvas = tk.Canvas(frame, bg='#172332', height=210,
                                highlightthickness=1, highlightbackground='#344c62',
                                cursor='arrow')
        self.canvas.pack(fill='both', expand=True, padx=14, pady=(4, 1))
        self.canvas.bind('<ButtonPress-1>', self._on_down)
        self.canvas.bind('<B1-Motion>', self._on_drag)
        self.canvas.bind('<ButtonRelease-1>', self._on_up)
        self.canvas.bind('<Motion>', self._on_hover)
        self.canvas.bind('<Configure>', lambda _: self._redraw())

        timeline = ctk.CTkFrame(frame, fg_color='transparent')
        timeline.pack(fill='x', padx=14, pady=(1, 6))
        self.ticks = []
        for alignment in ('w', 'center', 'e'):
            label = ctk.CTkLabel(timeline, text='0:00', text_color='#a6b5c8',
                                 font=ctk.CTkFont(size=11), anchor=alignment)
            label.pack(side='left', expand=True, fill='x')
            self.ticks.append(label)

        summary = ctk.CTkFrame(frame, fg_color='transparent')
        summary.pack(fill='x', padx=14, pady=(0, 8))
        self.readouts = []
        for index, title in enumerate(('Start', 'End', 'Duration')):
            card = ctk.CTkFrame(summary, fg_color='#323d47', corner_radius=7)
            card.grid(row=0, column=index, sticky='ew', padx=(0 if index == 0 else 4, 0))
            summary.grid_columnconfigure(index, weight=1)
            ctk.CTkLabel(card, text=title, text_color='#b7c1cc',
                         font=ctk.CTkFont(size=11)).pack(pady=(6, 0))
            value = ctk.CTkLabel(card, text='0.00 s',
                                  font=ctk.CTkFont(size=15, weight='bold'))
            value.pack(pady=(0, 7))
            self.readouts.append(value)

        controls = ctk.CTkFrame(frame, fg_color='transparent')
        controls.pack(fill='x', padx=14, pady=(1, 5))
        ctk.CTkButton(controls, text='Select Entire Audio',
                      fg_color='#414953', command=self._select_all).pack(side='left', padx=(0, 5))
        self.use_btn = ctk.CTkButton(controls, text='Use Selection',
                                     command=self._apply, state='disabled')
        self.use_btn.pack(side='right', padx=(5, 0))
        ctk.CTkButton(controls, text='Cancel', fg_color='#555',
                      command=self._close).pack(side='right', padx=5)
        self.hint = ctk.CTkLabel(frame,
            text='Drag to select  |  Drag a blue handle to trim  |  Drag highlighted audio to move  |  Shift+drag to reselect',
            text_color='#aab7c8', font=ctk.CTkFont(size=11))
        self.hint.pack(pady=(2, 10))
        threading.Thread(target=self._worker, daemon=True).start()

    def _worker(self):
        try:
            length, peaks = _decode_waveform(self.source)
            self.after(0, lambda: self._finish_load(length, peaks))
        except Exception as error:
            msg = str(error)
            try:
                self.after(0, lambda: self._load_error(msg))
            except RuntimeError:
                pass

    def _finish_load(self, length, peaks):
        if not self._alive:
            return
        self.length, self.peaks = length, peaks
        self.info.configure(text=f'Loaded {length:.2f} seconds  •  Drag either edge to trim, or the highlight to move'
                            + ('  •  First 10 minutes shown' if length >= MAX_WAVEFORM_SECONDS - .01 else ''))
        try:
            initial_start = max(0., float(self.parent_app.start_time.get()))
            duration = self.parent_app.duration.get().strip().lower()
            initial_end = length if duration == 'full' else initial_start + max(.01, float(duration))
        except (ValueError, AttributeError):
            initial_start, initial_end = 0., length
        self.start = min(initial_start, max(0., length - self.MIN_SELECTION))
        self.end = min(length, max(self.start + self.MIN_SELECTION, initial_end))
        self._update_display()

    def _load_error(self, message):
        if self._alive:
            self.info.configure(text='Unable to load waveform.')
            messagebox.showerror('Waveform Error', message, parent=self)

    def _x_at(self, time_value):
        return time_value / max(self.length, .001) * max(1, self.canvas.winfo_width())

    def _time_at(self, x):
        return max(0., min(self.length, x / max(1, self.canvas.winfo_width()) * self.length))

    def _pick_mode(self, x, shift=False):
        """Blue edge, highlighted middle, or background; Shift always reselects."""
        if shift:
            return 'new'
        a, b = self._x_at(self.start), self._x_at(self.end)
        if abs(x-a) <= self.HANDLE_TOLERANCE:
            return 'start'
        if abs(x-b) <= self.HANDLE_TOLERANCE:
            return 'end'
        if a < x < b:
            # The initial selection can span the entire song: still allow a new
            # selection without requiring a modifier when no outside area exists.
            if self.start <= .001 and self.end >= self.length - .001:
                return 'new'
            return 'move'
        return 'new'

    def _on_down(self, event):
        if not self.peaks:
            return
        mode = self._pick_mode(event.x, bool(event.state & 0x0001))
        time_value = self._time_at(event.x)
        self.drag = (mode, time_value, self.start, self.end)
        if mode == 'new':
            self.start = self.end = time_value
        self.canvas.configure(cursor={'start':'size_we','end':'size_we',
                                       'move':'arrow','new':'arrow'}[mode])
        self._update_display()

    def _on_drag(self, event):
        if self.drag is None:
            return
        mode, origin, original_start, original_end = self.drag
        value = self._time_at(event.x)
        minimum = min(self.MIN_SELECTION, self.length)
        if mode == 'start':
            self.start = max(0., min(original_end - minimum, value))
        elif mode == 'end':
            self.end = min(self.length, max(original_start + minimum, value))
        elif mode == 'move':
            span = original_end - original_start
            self.start = min(max(0., original_start + value - origin), max(0., self.length - span))
            self.end = self.start + span
        else:
            self.start, self.end = sorted((origin, value))
        self._update_display()

    def _on_up(self, event):
        if self.drag is None:
            return
        self._on_drag(event)
        self.drag = None
        self._on_hover(event)
        self._update_display()

    def _on_hover(self, event):
        if not self.peaks or self.drag is not None:
            return
        mode = self._pick_mode(event.x, bool(event.state & 0x0001))
        self.canvas.configure(cursor={
            'start':'size_we', 'end':'size_we',
            'move':'arrow', 'new':'arrow'}[mode])

    def _select_all(self):
        if self.length:
            self.drag = None
            self.start, self.end = 0., self.length
            self._update_display()

    def _update_display(self):
        if not self.peaks:
            return
        self.readouts[0].configure(text=f'{self.start:.2f} s')
        self.readouts[1].configure(text=f'{self.end:.2f} s')
        self.readouts[2].configure(text=f'{self.end-self.start:.2f} s')
        self.use_btn.configure(state='normal' if self.end - self.start >= self.MIN_SELECTION else 'disabled')
        for label, time_value in zip(self.ticks, (0., self.length/2, self.length)):
            m, s = divmod(int(time_value), 60)
            label.configure(text=f'{m}:{s:02d}')
        self._redraw()

    def _redraw(self):
        if not hasattr(self, 'canvas') or not self.peaks:
            return
        canvas = self.canvas
        canvas.delete('all')
        w, h = max(1, canvas.winfo_width()), max(1, canvas.winfo_height())
        mid = h / 2
        x1, x2 = self._x_at(self.start), self._x_at(self.end)
        canvas.create_line(0, mid, w, mid, fill='#4b5e70')
        canvas.create_rectangle(x1, 0, x2, h, fill='#214661', outline='')
        for i, amp in enumerate(self.peaks):
            x = i / max(1, len(self.peaks)-1) * w
            height = max(1., amp * (mid - 12))
            canvas.create_line(x, mid-height, x, mid+height,
                               fill='#8cd3ff' if x1 <= x <= x2 else '#597c9d', width=1)
        for x in (x1, x2):
            canvas.create_line(x, 0, x, h, fill='#8bd9ff', width=3)
            canvas.create_rectangle(x-6, mid-22, x+6, mid+22,
                                    fill='#a4e0ff', outline='#d8f3ff', width=1)
            canvas.create_line(x-2, mid-10, x-2, mid+10, fill='#467497')
            canvas.create_line(x+2, mid-10, x+2, mid+10, fill='#467497')

    def _apply(self):
        if self.end-self.start < self.MIN_SELECTION:
            messagebox.showwarning('Select a range', 'Select a non-empty audio section first.', parent=self)
            return
        self.parent_app.start_time.set(f'{self.start:.2f}')
        self.parent_app.duration.set(f'{self.end-self.start:.2f}')
        self._close()

    def _close(self):
        self._alive = False
        self.destroy()




def open_waveform_editor(parent):
    current = getattr(parent, 'waveform_window', None)
    if current is not None and current.winfo_exists():
        current.lift()
        current.focus_force()
        return
    parent.waveform_window = WaveformWindow(parent)
