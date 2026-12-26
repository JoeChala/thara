#!/usr/bin/env python3
"""Formats the Rust file that was just edited. Never blocks."""

import json
import subprocess
import sys

path = json.load(sys.stdin)["tool_input"].get("file_path", "")
if path.endswith(".rs"):
    subprocess.run(["rustfmt", "--edition", "2024", path], check=False, stderr=subprocess.DEVNULL)
