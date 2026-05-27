#!/bin/bash

# Find the directory where this bash script lives
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Run python from the venv relative to this script's directory
"$SCRIPT_DIR/.venv/bin/python3" "$SCRIPT_DIR/clipboard_tts.py" $1
