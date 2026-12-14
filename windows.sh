#!/bin/sh
set -eu
cd "$(dirname "$0")"
target=x86_64-pc-windows-gnu
cargo build --locked --release --target "$target"
folder=target/windows/VeyraDB
mkdir -p "$folder"
if [ -z "${PYWIN:-}" ]; then
    uv python install --install-dir target/python --no-bin cpython-3.12.16-windows-x86_64-none
    PYWIN=target/python/cpython-3.12.16-windows-x86_64-none
fi
test -f "$PYWIN/pythonw.exe"
rustc --edition 2024 --target "$target" -C linker="${CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER:-x86_64-w64-mingw32-gcc}" -O windows.rs -o "$folder/VeyraDB.exe"
cp "target/$target/release/veyradb.exe" "$folder/veyra-cli.exe"
cp README.md "$folder"
mkdir -p "$folder/runtime"
for part in DLLs Lib tcl LICENSE.txt; do
    cp -R "$PYWIN/$part" "$folder/runtime/"
done
cp "$PYWIN"/*.dll "$PYWIN"/*.exe "$folder/runtime/"
(cd target/windows && zip -q -FS -r ../../site/veyradb-0.2.0-windows-x64.zip VeyraDB -x '*/__pycache__/*' '*.pyc')
(cd site && sha256sum veyradb-0.2.0-* > SHA256SUMS)
