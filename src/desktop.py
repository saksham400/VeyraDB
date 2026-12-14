"""Native VeyraDB editor. Rust owns all database operations."""
import json
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

INK, MUTED, GREEN, PALE = "#132e30", "#506969", "#006d59", "#eef4f1"
FACE = "Segoe UI" if sys.platform == "win32" else "DejaVu Sans"
FONT = (FACE, 11)
MONO = ("Consolas" if sys.platform == "win32" else "DejaVu Sans Mono", 11)


def label(parent, text, color=INK, font=FONT):
    return tk.Label(parent, text=text, fg=color, bg=parent["bg"], font=font)


def button(parent, text, action, bg=GREEN, fg="white"):
    return tk.Button(parent, text=text, command=action, font=FONT, bg=bg,
                     fg=fg, activebackground="#bcebd7", activeforeground=INK,
                     relief="flat", bd=0, padx=15, pady=9, cursor="hand2")


def entry(parent, variable):
    return tk.Entry(parent, textvariable=variable, font=MONO, fg=INK, bg="white",
                    relief="flat", highlightthickness=1, highlightbackground="#bbcfc9",
                    highlightcolor=GREEN, readonlybackground=PALE)


class Explorer:
    def __init__(self, root, binary):
        self.binary = binary
        self.root = root
        self.rows = {}
        self.selected = None
        self.query = tk.StringVar()
        self.key = tk.StringVar()
        root.title("VeyraDB  •  " + str(Path("data.vdb").resolve()))
        scale = max(1, root.winfo_fpixels("1i") / 105)
        root.geometry(f"{int(1040*scale)}x{int(660*scale)}")
        root.minsize(int(850*scale), int(540*scale))
        root.configure(bg="white")
        top = tk.Frame(root, bg=INK, padx=24, pady=16)
        top.pack(fill="x")
        mark = tk.Canvas(top, width=36, height=32, bg=INK, highlightthickness=0)
        mark.pack(side="left", padx=(0, 7))
        mark.create_polygon(0, 5, 9, 5, 17, 20, 25, 5, 34, 5, 21, 29, 13, 29, fill="#a7ffdb")
        mark.create_polygon(11, 3, 23, 3, 17, 14, fill="#53c69e")
        label(top, "VeyraDB", "#acffd8", (FACE, 17, "bold")).pack(side="left")
        label(top, "Local database    /    data.vdb", "white", MONO).pack(side="right")
        side = tk.Frame(root, bg=PALE, padx=20, pady=22)
        side.pack(side="left", fill="y")
        tools = tk.Frame(side, bg=PALE)
        tools.pack(fill="x")
        self.count = label(tools, "Keys", INK, (FACE, 12, "bold"))
        self.count.pack(side="left")
        button(tools, "+ New key", self.new).pack(side="right")
        label(side, "Search keys", MUTED).pack(anchor="w", pady=(20, 5))
        self.search = entry(side, self.query)
        self.search.pack(fill="x", ipady=8)
        root.bind("<Control-f>", self.find)
        self.search.bind("<Escape>", lambda _: self.query.set(""))
        self.query.trace_add("write", lambda *_: self.render())
        box = tk.Frame(side, bg=PALE)
        box.pack(fill="both", expand=True, pady=12)
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", font=MONO, rowheight=int(36*scale), background=PALE,
                        fieldbackground=PALE, foreground=INK, borderwidth=0)
        style.map("Treeview", background=[("selected", "#b9e9d8")],
                  foreground=[("selected", "#004838")])
        self.keys = ttk.Treeview(box, columns=("name",), show="", selectmode="browse")
        self.keys.column("name", width=int(240*scale))
        self.keys.pack(fill="both", expand=True)
        self.keys.bind("<<TreeviewSelect>>", self.pick)
        self.empty = label(box, "", MUTED)
        button(side, "Refresh", self.refresh, "white", GREEN).pack(fill="x")
        label(side, "Ctrl+F  Search     Ctrl+N  New", MUTED, (FACE, 9)).pack(pady=(12, 0))
        panel = tk.Frame(root, bg="white", padx=30, pady=20)
        panel.pack(fill="both", expand=True)
        self.title = label(panel, "", INK, (FACE, 18, "bold"))
        self.title.pack(anchor="w")
        label(panel, "Key", MUTED).pack(anchor="w", pady=(16, 5))
        self.name = entry(panel, self.key)
        self.name.pack(fill="x", ipady=9)
        toolbar = tk.Frame(panel, bg="white")
        toolbar.pack(fill="x", pady=(16, 6))
        label(toolbar, "Value", MUTED).pack(side="left")
        self.size = label(toolbar, "", MUTED, (FACE, 9))
        self.size.pack(side="left", padx=8)
        button(toolbar, "Copy", self.copy, PALE, GREEN).pack(side="right")
        button(toolbar, "Format JSON", self.pretty, PALE, GREEN).pack(side="right", padx=8)
        actions = tk.Frame(panel, bg="white")
        actions.pack(side="bottom", fill="x", pady=(16, 0))
        button(actions, "Save   Ctrl+S", self.save).pack(side="left")
        self.status = label(actions, "", MUTED)
        self.status.pack(side="left", padx=12)
        self.delete = button(actions, "Delete", self.remove, "#fff1ed", "#a63829")
        self.delete.pack(side="right")
        self.value = tk.Text(panel, font=MONO, fg=INK, wrap="word", undo=True,
                             padx=12, pady=12, relief="flat", highlightthickness=1,
                             highlightbackground="#bbcfc9", highlightcolor=GREEN)
        self.value.pack(fill="both", expand=True)
        root.bind("<Control-s>", lambda _: self.save())
        root.bind("<Control-n>", lambda _: self.new())
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.value.bind("<<Modified>>", self.changed)
        self.key.trace_add("write", self.changed)
        self.refresh()

    def read(self, mutation=None):
        result = subprocess.run([self.binary, "records"], capture_output=True,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                                input=json.dumps(mutation).encode() if mutation else b"")
        if result.returncode:
            messagebox.showerror("Database error", result.stderr.decode(errors="replace"))
            return False
        self.rows = json.loads(result.stdout)
        return True

    def find(self, _):
        self.search.focus_set()
        self.search.selection_range(0, "end")
        return "break"

    def text(self):
        return self.value.get("1.0", "end-1c")

    def changed(self, *_):
        self.value.edit_modified(False)
        text = self.text()
        self.size.config(text=f"{len(text.encode('utf8')):,} bytes")
        if self.key.get() != (self.selected or "") or text != self.rows.get(self.selected, ""):
            self.status.config(text="Unsaved changes", fg="#99520a")
        elif self.status["text"] == "Unsaved changes":
            self.status.config(text="")

    def copy(self):
        self.root.clipboard_clear()
        self.root.clipboard_append(self.text())
        self.status.config(text="Copied" if self.status["text"] != "Unsaved changes" else "Copied · unsaved")

    def pretty(self):
        # Preserve numeric precision, duplicate keys and original string escapes.
        import re
        try:
            source = self.text()
            json.loads(source)
            tokens = re.findall(r'"(?:[^"\\]|\\.)*"|[^\s"{}\[\],:]+|[^\s]', source)
            out = []
            depth = 0
            previous = None
            for token in tokens:
                if token in ("}", "]"):
                    depth -= 1
                    if previous not in ("{", "["):
                        out.append("\n" + "  " * depth)
                elif previous in ("{", "[", ","):
                    out.append("\n" + "  " * depth)
                out.append(": " if token == ":" else token)
                if token in ("{", "["):
                    depth += 1
                previous = token
            formatted = "".join(out)
        except (ValueError, RecursionError):
            return messagebox.showerror("Invalid JSON", "Check your JSON syntax and try again.")
        self.value.edit_separator()
        self.value.replace("1.0", "end-1c", formatted)
        self.value.edit_separator()

    def render(self):
        self.keys.delete(*self.keys.get_children())
        query = self.query.get().casefold()
        for key in self.rows:
            if query in key.casefold():
                item = self.keys.insert("", "end", values=(key,))
                if key == self.selected:
                    self.keys.selection_set(item)
                    self.keys.focus(item)
                    self.keys.see(item)
        count = len(self.keys.get_children())
        self.count.config(text=f"Keys ({count})")
        self.empty.place_forget()
        if not count:
            self.empty.config(text="No matching keys" if query else "Save your first record\nto see it here.")
            self.empty.place(relx=.5, rely=.25, anchor="center")

    def edit(self, key=None, status=""):
        self.selected = key
        self.title.config(text="Edit record" if key else "New record")
        self.name.config(state="readonly" if key else "normal")
        self.key.set(key or "")
        self.value.delete("1.0", "end")
        self.value.insert("1.0", self.rows.get(key, ""))
        self.value.edit_reset()
        self.delete.config(state="normal" if key else "disabled")
        self.status.config(text=status, fg=GREEN)
        self.render()

    def discard(self):
        clean = (self.key.get() == (self.selected or "") and
                 self.value.get("1.0", "end-1c") == self.rows.get(self.selected, ""))
        return clean or messagebox.askyesno("Unsaved edits", "Discard your changes?")

    def pick(self, _):
        selection = self.keys.selection()
        if selection:
            key = self.keys.set(selection[0], "name")
            if key == self.selected:
                return
            if self.discard():
                self.edit(key)
            else:
                self.render()

    def new(self):
        if self.discard():
            self.edit()
            self.name.focus_set()

    def refresh(self):
        if self.discard() and self.read():
            self.edit(self.selected if self.selected in self.rows else None)

    def save(self):
        key = self.key.get()
        if not key or any(c.isspace() for c in key):
            return messagebox.showerror("Invalid key", "Enter a key without whitespace.")
        if key != self.selected and key in self.rows:
            if not messagebox.askyesno("Existing key", "Replace the existing value?"):
                return
        if self.read([key, self.value.get("1.0", "end-1c")]):
            self.query.set("")
            self.edit(key, "Saved")

    def remove(self):
        if self.selected and messagebox.askyesno("Delete record", f"Delete {self.selected}?"):
            if self.read([self.selected, None]):
                self.edit(status="Deleted")

    def close(self):
        if self.discard():
            self.root.destroy()


if __name__ == "__main__":
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.user32.SetProcessDPIAware()
    window = tk.Tk()
    Explorer(window, sys.argv[1])
    window.mainloop()
