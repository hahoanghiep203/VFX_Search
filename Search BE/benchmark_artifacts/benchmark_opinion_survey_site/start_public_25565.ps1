$ErrorActionPreference = "Stop"

$env:SURVEY_HOST = "0.0.0.0"
$env:SURVEY_PORT = "25565"

Write-Host "Starting VFX survey server on http://0.0.0.0:25565"
Write-Host "People on your network should use http://YOUR_PC_IP:25565"
Write-Host "For internet access, forward TCP port 25565 on your router to this PC."
Remove-Item -Recurse -Force "__pycache__" -ErrorAction SilentlyContinue
python server.py
