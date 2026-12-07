#!/bin/bash
# Starts a local web server for this folder and opens it in your browser. Close this window to stop it.
cd "$(dirname "$0")"
(sleep 1; open "http://localhost:8080") &
python3 -m http.server 8080
