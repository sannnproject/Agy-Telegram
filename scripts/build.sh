#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
command -v cargo >/dev/null 2>&1 || { echo "[ERROR] Rust/Cargo belum terpasang."; exit 1; }
cd "$ROOT/rust/agent-core"
cargo build --release
mkdir -p "$ROOT/bin"
cp target/release/sann404-agent-core "$ROOT/bin/sann404-agent-core"
chmod 755 "$ROOT/bin/sann404-agent-core"
echo "[OK] Rust Core: $ROOT/bin/sann404-agent-core"
