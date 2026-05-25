#!/usr/bin/env bash
set -euo pipefail

export SURVEY_HOST=0.0.0.0
export SURVEY_PORT=25565

echo "Clearing Python cache..."
find . -type d -name "__pycache__" -prune -exec rm -rf {} +

echo "Starting VFX survey server on http://0.0.0.0:25565"
echo "People on your network should use http://YOUR_SERVER_IP:25565"
echo "For internet access, forward TCP port 25565 to this server."
python3 -B server.py
