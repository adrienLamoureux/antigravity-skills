#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
agy plugin validate --strict "$ROOT/plugins/craft-kit"
python3 -m py_compile "$ROOT"/plugins/craft-kit/skills/craft/scripts/*.py
python3 -I -m unittest discover -s "$ROOT/plugins/craft-kit/skills/craft/scripts" -p 'test_*.py' -v
