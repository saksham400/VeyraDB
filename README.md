# VeyraDB 0.2.0

Local key-value storage with a native desktop editor and terminal shell.

[Download for Windows x64](site/veyradb-0.2.0-windows-x64.zip?raw=true) · [Download for Linux x86-64](site/veyradb-0.2.0-linux-x86_64.tar.gz?raw=true) · [SHA-256 checksums](site/SHA256SUMS)

## Windows x64 download

Extract the entire ZIP to a writable folder. Double-click VeyraDB.exe. Keep
the runtime folder and veyra-cli.exe alongside it. The editor stores data.vdb
next to the launcher. In PowerShell from the same folder run .\veyra-cli.exe cli.
The portable build includes CPython 3.12 with Tk from python-build-standalone.
See runtime/LICENSE.txt and runtime/tcl for license notices. The build is unsigned.

Use Ctrl+F to search and Esc to clear your search. Format JSON changes whitespace
in the editor. Review changes and use Ctrl+S to persist them.

## Linux download

Use Linux x86-64 with glibc 2.39 or newer, libgcc, and Python 3.9+ with
Tk for the graphical editor (e.g. Ubuntu 24.04 with python3-tk).
Extract the archive to a writable folder and run:

    ./veyradb
    ./veyradb cli

Run from the folder containing your existing data.vdb to reuse it. The current
working directory controls where data is saved. No server is needed.
Use Ctrl+N for a new key, Ctrl+S to save, and Refresh after shell edits.

    SET user:1 Ada Lovelace
    GET user:1
    LIST
    DEL user:1
    EXIT

Keys are case-sensitive text without whitespace. Values are UTF-8 text.
Use the editor for multiline values. The CLI displays quoted, escaped values.

## Development

Install Rust 1.90+ with Cargo. Run ./veyra gui or ./veyra cli from the checkout.
Run cargo test --locked, then cargo build --release --locked and
python3 tests/desktop.py with a graphical display. The desktop test uses a temporary
database. Add --capture with ImageMagick to regenerate the website screenshot.

Run ./package.sh to rebuild the Linux archive and checksum in site/.
Serve site/ as static files, e.g. python3 -m http.server 8080 --directory site.
Only distribute the site folder. The download includes the CLI and embedded Tk UI.

## Storage

The VDB1 header is followed by sorted key/value pairs, each string prefixed
by its byte length as a little-endian u32. Each mutation locks a companion
file, reloads the map, syncs a temporary snapshot and renames it over the
previous file. Use a local filesystem and leave the lock file in place.

Designed for small datasets. Each operation reads the full file and writes
replace the full snapshot. The last edit wins. Data is unencrypted. Keep backups.

## Cross-build Windows from Linux

Install the Rust x86_64-pc-windows-gnu target and MinGW-w64, zip and uv.
Run ./package.sh followed by ./windows.sh. The latter accepts PYWIN pointing
to an existing Windows x64 Python runtime. Otherwise it uses uv to fetch one.
The tests accept VEYRA_TEST_BINARY pointing to the compiled Windows CLI.
