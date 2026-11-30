#!/usr/bin/env bash
# Linux: startet JuleText und öffnet den Browser.
cd "$(dirname "$0")"
(sleep 6 && xdg-open "http://127.0.0.1:5055" >/dev/null 2>&1) &
.venv/bin/python app.py
