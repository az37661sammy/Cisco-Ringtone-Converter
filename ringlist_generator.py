"""Cisco Ringtone Converter: Ringlist / wideband Ringlist generator (v1.2 dev)."""
from pathlib import Path
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape
import customtkinter as ctk
import sys
from tkinter import filedialog, messagebox
from tkinterdnd2 import DND_FILES

MAX_RINGS = 50
MAX_NAME = 25


def build_xml(entries, output_type, entries_only=False):
    """Create four-space-indented Cisco Ringlist XML; accepts mixed RAW/RWB files."""
    if not entries:
        raise ValueError('Add at least one .raw or .rwb ringtone first.')
    if len(entries) > MAX_RINGS:
        raise ValueError(f'A ringtone list supports at most {MAX_RINGS} entries.')
    blocks = []
    for title, filename in entries:
        title, filename = title.strip(), filename.strip()
        if not title or not filename:
            raise ValueError('Every ringtone needs a display name and a file name.')
        if len(title) > MAX_NAME or len(filename) > MAX_NAME:
            raise ValueError('Display names and filenames must be 25 characters or fewer.')
        if '/' in filename or chr(92) in filename or Path(filename).name != filename:
            raise ValueError(f'Use a filename without a folder: {filename}')
        if Path(filename).suffix.lower() not in ('.raw', '.rwb'):
            raise ValueError(f'Only .raw and .rwb files are allowed: {filename}')
        blocks.append('    <Ring>\n'
                      '        <DisplayName>' + escape(title) + '</DisplayName>\n'
                      '        <FileName>' + escape(filename) + '</FileName>\n'
                      '    </Ring>')
    body = '\n'.join(blocks) + '\n'
    if entries_only:
        return body
    return '<CiscoIPPhoneRingList>\n' + body + '</CiscoIPPhoneRingList>\n'



def validate_xml(text, output_type):
    """Validate an XML document; RAW and RWB references may be mixed."""
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ValueError(f'Invalid XML: {exc}') from exc
    if root.tag != 'CiscoIPPhoneRingList':
        raise ValueError('Root tag must be CiscoIPPhoneRingList.')
    rings = list(root)
    if not rings or len(rings) > MAX_RINGS:
        raise ValueError('XML must contain between 1 and 50 Ring elements.')
    for element in rings:
        if element.tag != 'Ring' or len(element) != 2 or [c.tag for c in element] != ['DisplayName','FileName']:
            raise ValueError('Each Ring must contain DisplayName followed by FileName.')
        title = (element.findtext('DisplayName') or '').strip()
        filename = (element.findtext('FileName') or '').strip()
        if not title or not filename or len(title) > MAX_NAME or len(filename) > MAX_NAME:
            raise ValueError('DisplayName and FileName must contain 1-25 characters.')
        if Path(filename).suffix.lower() not in ('.raw', '.rwb') or '/' in filename or chr(92) in filename:
            raise ValueError(f'Unsupported ringtone filename: {filename}')
    return True



def _set_project_icon(window):
    """Set our project icon; delay a second pass for CTkToplevel initialization."""
    root = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent))
    path = root / 'assets' / 'app.ico'
    if path.is_file():
        try:
            window.iconbitmap(str(path))
            window.after(150, lambda: window.winfo_exists() and window.iconbitmap(str(path)))
        except Exception:
            pass


class RinglistWindow(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title('Ringlist XML Generator')
        _set_project_icon(self)
        self.geometry('760x730')
        self.minsize(660, 580)
        self.transient(parent)
        self.entries = []  # [filename, display_name]
        self.mode = ctk.StringVar(value='RAW')
        self.editor_text = None
        self.editor_window = None
        self._build()
        self.after(100, self.lift)

    def _build(self):
        outer = ctk.CTkFrame(self)
        outer.pack(fill='both', expand=True, padx=16, pady=16)
        ctk.CTkLabel(outer, text='Ringlist XML Generator', font=ctk.CTkFont(size=23, weight='bold')).pack(pady=(12, 5))
        ctk.CTkLabel(outer, text='Note: Only .raw and .rwb files are allowed. Convert MP3, OGG, or other formats first.',
                     text_color='gray').pack(pady=(0, 12))
        format_row = ctk.CTkFrame(outer, fg_color='transparent')
        format_row.pack(fill='x', padx=14)
        ctk.CTkLabel(format_row, text='Output:', width=80).pack(side='left')
        ctk.CTkSegmentedButton(format_row, values=['RAW', 'RWB'], variable=self.mode,
                                command=lambda _: self.refresh()).pack(side='left', padx=8)
        self.out_label = ctk.CTkLabel(format_row, text='Ringlist.xml')
        self.out_label.pack(side='left', padx=12)
        ctk.CTkButton(format_row, text='Add files', width=105, command=self.add_files).pack(side='right')

        drop_area = ctk.CTkFrame(outer, height=72, border_width=2,
                                 border_color='#367BB0', corner_radius=10)
        drop_area.pack(fill='x', padx=14, pady=(12, 3))
        drop_area.pack_propagate(False)
        drop_label = ctk.CTkLabel(
            drop_area,
            text='Drag & Drop .RAW or .RWB Files Here\n(or use Add files)',
            font=ctk.CTkFont(size=15, weight='bold'),
            text_color='#559ED8',
        )
        drop_label.pack(fill='both', expand=True, padx=8, pady=4)
        for target in (drop_area, drop_label):
            target.drop_target_register(DND_FILES)
            target.dnd_bind('<<Drop>>', self._drop_files)

        self.counter = ctk.CTkLabel(outer, text='0 ringtones selected', text_color='gray')
        self.counter.pack(anchor='w', padx=18, pady=(12, 2))
        self.rows = ctk.CTkScrollableFrame(outer, height=270)
        self.rows.pack(fill='both', expand=True, padx=14, pady=(0, 9))
        self.refresh()

        buttons = ctk.CTkFrame(outer, fg_color='transparent')
        buttons.pack(fill='x', padx=14, pady=(5, 8))
        ctk.CTkButton(buttons, text='Copy Full XML', command=lambda: self.copy_xml(False)).pack(side='left', padx=(0, 7))
        ctk.CTkButton(buttons, text='Copy Entries', command=lambda: self.copy_xml(True)).pack(side='left', padx=(0, 7))
        ctk.CTkButton(buttons, text='Save XML', command=self.save_xml).pack(side='left', padx=(0, 7))
        ctk.CTkButton(buttons, text='Advanced Edit', fg_color='#555', command=self.advanced_edit).pack(side='left')
        ctk.CTkLabel(outer, text='Important: XML references filenames only. Upload the matching .raw/.rwb audio files to your TFTP/provisioning server too.',
                     text_color='gray', wraplength=680, justify='left').pack(padx=14, pady=(6, 12), anchor='w')

    def add_files(self):
        paths = filedialog.askopenfilenames(parent=self, title='Add Cisco ringtone files',
                                            filetypes=[('Cisco ringtone files', '*.raw *.rwb'), ('All files', '*.*')])
        self._import_paths(paths)

    def _drop_files(self, event):
        # Tk parses Windows Explorer drag data, including paths with spaces.
        try:
            paths = self.tk.splitlist(event.data)
        except Exception as exc:
            messagebox.showerror('Cannot read dropped files', str(exc), parent=self)
            return 'break'
        self._import_paths(paths)
        return 'break'

    def _import_paths(self, paths):
        existing = {item[0].lower() for item in self.entries}
        rejected = []
        for path in paths:
            p = Path(path)
            if p.suffix.lower() not in ('.raw', '.rwb'):
                rejected.append(p.name)
                continue
            if p.name.lower() in existing:
                continue
            self.entries.append([p.name, p.stem[:MAX_NAME]])
            existing.add(p.name.lower())
        self.refresh()
        if rejected:
            messagebox.showwarning(
                'Unsupported Audio Format',
                'Only .raw and .rwb files are allowed. Convert MP3, OGG, WAV or other audio files using the main converter first.\n\nRejected:\n' + '\n'.join(rejected[:10]),
                parent=self)


    def filtered(self):
        # Preserve imported RAW and RWB entries together for either XML list.
        return list(self.entries)


    def refresh(self):
        if not hasattr(self, 'rows'):
            return
        for child in self.rows.winfo_children():
            child.destroy()
        mode = self.mode.get()
        self.out_label.configure(text='Ringlist.xml' if mode == 'RAW' else 'Ringlist-wb.xml')
        visible = self.filtered()
        self.counter.configure(text=f'{len(visible)} ringtone(s) in current list · {len(self.entries)} file(s) imported')
        for pos, item in enumerate(visible):
            line = ctk.CTkFrame(self.rows)
            line.pack(fill='x', pady=3)
            ctk.CTkLabel(line, text=item[0], width=240, anchor='w').pack(side='left', padx=7)
            name = ctk.CTkEntry(line, width=180)
            name.insert(0, item[1])
            name.pack(side='left', padx=4, fill='x', expand=True)
            name.bind('<FocusOut>', lambda e, selected=item, inputbox=name: self._set_name(selected, inputbox))
            name.bind('<Return>', lambda e, selected=item, inputbox=name: self._set_name(selected, inputbox))
            ctk.CTkButton(line, text='↑', width=29, command=lambda selected=item: self._move(selected, -1)).pack(side='left', padx=2)
            ctk.CTkButton(line, text='↓', width=29, command=lambda selected=item: self._move(selected, 1)).pack(side='left', padx=2)
            ctk.CTkButton(line, text='×', width=29, fg_color='#784040',
                          command=lambda selected=item: self._remove(selected)).pack(side='left', padx=2)

    def _set_name(self, item, inputbox):
        item[1] = inputbox.get()

    def _move(self, item, step):
        shown = self.filtered()
        index = shown.index(item)
        new = index + step
        if new < 0 or new >= len(shown):
            return
        other = shown[new]
        a, b = self.entries.index(item), self.entries.index(other)
        self.entries[a], self.entries[b] = self.entries[b], self.entries[a]
        self.refresh()

    def _remove(self, item):
        self.entries.remove(item)
        self.refresh()

    def _xml(self, entries_only=False):
        return build_xml([(item[1], item[0]) for item in self.filtered()], self.mode.get(), entries_only)

    def copy_xml(self, entries_only=False):
        try:
            result = self._xml(entries_only)
        except ValueError as exc:
            messagebox.showerror('Cannot generate XML', str(exc), parent=self)
            return
        self.clipboard_clear()
        self.clipboard_append(result)
        messagebox.showinfo('Copied', 'XML entries copied. Paste them inside the existing root element.' if entries_only else
                            'Full XML copied. Replace an existing XML file only if you intend to replace its complete ringtone list.', parent=self)

    def save_xml(self):
        try:
            xml = self._xml()
        except ValueError as exc:
            messagebox.showerror('Cannot generate XML', str(exc), parent=self)
            return
        filename = 'Ringlist.xml' if self.mode.get() == 'RAW' else 'Ringlist-wb.xml'
        path = filedialog.asksaveasfilename(parent=self, title='Save ringtone list',
                                            initialfile=filename, defaultextension='.xml',
                                            filetypes=[('XML files', '*.xml')])
        if path:
            Path(path).write_text(xml, encoding='utf-8')
            messagebox.showinfo('Saved', f'Saved: {path}\n\nRemember to upload the matching ringtone audio files.', parent=self)

    def advanced_edit(self):
        try:
            generated = self._xml()
        except ValueError as exc:
            messagebox.showerror('Cannot edit XML', str(exc), parent=self)
            return
        if not messagebox.askokcancel('Warning — Advanced XML Editing',
                                     'Editing XML tags or filenames incorrectly may prevent the phone from loading ringtones.\n\n'
                                     'Only change XML you understand. The original generated XML can be restored.\n\nContinue?',
                                     icon='warning', parent=self):
            return
        if self.editor_window is not None and self.editor_window.winfo_exists():
            self.editor_window.lift()
            return
        dialog = ctk.CTkToplevel(self)
        self.editor_window = dialog
        dialog.title('Advanced XML Editor')
        _set_project_icon(dialog)
        dialog.geometry('720x580')
        dialog.transient(self)
        editor = ctk.CTkTextbox(dialog, wrap='none', font=ctk.CTkFont(family='Consolas', size=13))
        editor.pack(fill='both', expand=True, padx=12, pady=12)
        editor.insert('1.0', generated)
        bar = ctk.CTkFrame(dialog, fg_color='transparent')
        bar.pack(fill='x', padx=12, pady=(0, 12))

        def validate():
            try:
                validate_xml(editor.get('1.0', 'end-1c'), self.mode.get())
            except ValueError as exc:
                messagebox.showerror('XML validation failed', str(exc), parent=dialog)
                return False
            messagebox.showinfo('Valid XML', 'XML structure and filenames passed validation.', parent=dialog)
            return True

        def copy():
            text = editor.get('1.0', 'end-1c')
            try:
                validate_xml(text, self.mode.get())
            except ValueError as exc:
                messagebox.showerror('Cannot copy invalid XML', str(exc), parent=dialog)
                return
            dialog.clipboard_clear()
            dialog.clipboard_append(text)
            messagebox.showinfo('Copied', 'Validated XML copied.', parent=dialog)

        def save():
            text = editor.get('1.0', 'end-1c')
            try:
                validate_xml(text, self.mode.get())
            except ValueError as exc:
                messagebox.showerror('Cannot save invalid XML', str(exc), parent=dialog)
                return
            filename = 'Ringlist.xml' if self.mode.get() == 'RAW' else 'Ringlist-wb.xml'
            path = filedialog.asksaveasfilename(parent=dialog, initialfile=filename, defaultextension='.xml',
                                                filetypes=[('XML files', '*.xml')])
            if path:
                Path(path).write_text(text + ('\n' if not text.endswith('\n') else ''), encoding='utf-8')
                messagebox.showinfo('Saved', f'Saved: {path}', parent=dialog)

        ctk.CTkButton(bar, text='Validate', command=validate).pack(side='left', padx=3)
        ctk.CTkButton(bar, text='Restore Original', command=lambda: (editor.delete('1.0', 'end'), editor.insert('1.0', generated))).pack(side='left', padx=3)
        ctk.CTkButton(bar, text='Copy XML', command=copy).pack(side='left', padx=3)
        ctk.CTkButton(bar, text='Save As', command=save).pack(side='left', padx=3)


def open_ringlist_generator(parent):
    current = getattr(parent, 'ringlist_window', None)
    if current is not None and current.winfo_exists():
        current.lift()
        current.focus_force()
        return
    parent.ringlist_window = RinglistWindow(parent)
