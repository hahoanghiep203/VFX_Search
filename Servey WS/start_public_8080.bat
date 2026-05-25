@echo off
set SURVEY_HOST=0.0.0.0
set SURVEY_PORT=8080
echo Starting VFX survey server on http://0.0.0.0:8080
echo People on your network should use http://YOUR_PC_IP:8080
echo For internet access, forward TCP port 8080 on your router to this PC.
if exist __pycache__ rmdir /s /q __pycache__
python server.py
