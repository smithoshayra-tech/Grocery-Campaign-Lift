#!/usr/bin/env bash
# Rebuild everything from the public source data. Needs Python 3.10+, git and R.
set -euo pipefail
cd "$(dirname "$0")"
for s in src/0*.py; do echo "== $s"; python3 "$s"; done
