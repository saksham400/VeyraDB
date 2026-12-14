#!/bin/sh
set -eu
cd "$(dirname "$0")"
test "$(uname -sm)" = "Linux x86_64"
cargo build --release --locked
file=veyradb-0.2.0-linux-x86_64.tar.gz
tar -czf "site/$file" README.md -C target/release veyradb
(cd site && sha256sum veyradb-0.2.0-* > SHA256SUMS)
