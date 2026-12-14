"""Run after cargo build --release on a desktop or virtual display."""
import os
import subprocess
import sys
import tempfile
import time
import shutil
import tkinter as tk
from pathlib import Path
from unittest.mock import patch

repo = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(repo / "src"))
from desktop import Explorer

binary = Path(os.environ.get("VEYRA_TEST_BINARY", repo / "target/release/veyradb"))
if "--isolated" not in sys.argv:
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), *sys.argv[1:], "--isolated"],
                       cwd=folder, check=True, env=dict(os.environ, VEYRA_TEST_DIR=folder))
        # Windows console processes can briefly retain the working directory.
        for attempt in range(20):
            try:
                shutil.rmtree(folder)
                break
            except PermissionError:
                time.sleep(0.1)
    sys.exit()

if not Path.cwd().samefile(os.environ["VEYRA_TEST_DIR"]):
    raise RuntimeError("Expected an isolated test directory")

root = tk.Tk()
app = Explorer(root, binary)
for key in ["app:theme", "cache:ttl", "project:atlas", "session:42", "user:001", "user:002"]:
    app.new()
    app.key.set(key)
    app.value.insert("1.0", "Test")
    app.save()
app.query.set("ATLAS")
assert len(app.keys.get_children()) == 1
root.update()
app.keys.selection_set(app.keys.get_children()[0])
app.keys.event_generate("<<ListboxSelect>>")
root.update()
assert app.selected == "project:atlas"
app.value.delete("1.0", "end")
app.value.insert("1.0", '{\n  "name": "Atlas",\n  "owner": "Mira",\n  "status": "active",\n  "tags": ["maps", "design"]\n}')
app.save()
app.refresh()
root.update()
if "--capture" in sys.argv:
    subprocess.run(["import", "-window", str(root.winfo_id()), str(repo / "site/editor.png")], check=True)
assert b"Mira" in subprocess.check_output([binary, "cli"], input=b"GET project:atlas\n", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
with patch("tkinter.messagebox.askyesno", return_value=True):
    app.remove()
assert "project:atlas" not in app.rows
app.new()
app.key.set("sample")
app.value.insert("1.0", '{"n":1}')
app.pretty()
root.update()
assert app.text() == '{\n  "n": 1\n}'
assert app.status["text"] == "Unsaved changes"
app.copy()
assert root.clipboard_get() == app.text()
app.find(None)
assert app.search.selection_present() or not app.query.get()
root.destroy()
