# VFX Search Opinion Survey Hosting

Run this folder with `server.py` when you want Google-Forms-style response collection.

Required files:
- `index.html`
- `images/*.gif`
- `server.py`
- `benchmark_opinion_survey_cases.json` is included for reference and audit, but the HTML embeds the survey data directly.

Run locally:
- `python server.py`
- Open `http://127.0.0.1:8000`.
- The SQLite database is created at `data/survey_responses.sqlite3`.

Run publicly on this PC:
- PowerShell: `./start_public_25565.ps1`
- Batch/cmd: `start_public_25565.bat`
- Ubuntu/Linux: `bash start_public_25565.sh`
- This binds the server to `0.0.0.0:25565`.
- People on the same LAN open `http://YOUR_PC_IP:25565`.
- To reach it from the internet, forward TCP port `25565` on your router to this PC's LAN IP and allow TCP `25565` in Windows Firewall.
- `0.0.0.0` is only the bind address. Reviewers cannot browse to `0.0.0.0`; they need your LAN IP, public IP, or domain name.

Clear cache and restart on Ubuntu:
- Stop the old server with `Ctrl+C`.
- Run `find . -type d -name "__pycache__" -prune -exec rm -rf {} +`.
- Start again with `bash start_public_25565.sh`.
- In the browser, use `Ctrl+F5` or open `http://YOUR_SERVER_IP:25565/?v=2`.

Useful endpoints:
- `POST /api/responses` stores one complete survey submission.
- `GET /api/responses` lists saved submissions.
- `GET /api/responses.csv` exports saved case answers as CSV.

Static hosting fallback:
- If hosted on Netlify/GitHub Pages without the Python server, the submit button cannot save to SQLite. Use the Python server for response collection.

Image view: View 2 / 45-degree, using looping GIFs generated from `Unity CLI/VFXData/Frames/*/*_1.png`.
