@echo off
set SURVEY_HOST=0.0.0.0
set SURVEY_PORT=25565
echo Starting VFX survey server on http://0.0.0.0:25565
echo People on your network should use http://YOUR_PC_IP:25565
echo For internet access, forward TCP port 25565 on your router to this PC.
if exist __pycache__ rmdir /s /q __pycache__
python server.py
