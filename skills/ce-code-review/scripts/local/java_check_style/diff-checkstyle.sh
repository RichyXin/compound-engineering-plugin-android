#!/bin/bash
# Keep the existing entry point for macOS Bash 3.2 and published callers.
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(sys.version_info.major != 3)' >/dev/null 2>&1 && { echo "$c"; break; }; done)"
[ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; }
exec "$PY" "$(dirname "$0")/diff_checkstyle.py" "$@"
