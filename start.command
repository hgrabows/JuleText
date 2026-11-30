#!/bin/zsh
# macOS: Doppelklick startet JuleText und öffnet den Browser.
cd "$(dirname "$0")"
(sleep 6 && open "http://127.0.0.1:5055") &
.venv/bin/python app.py
