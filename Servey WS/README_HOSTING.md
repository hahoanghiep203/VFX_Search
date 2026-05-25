# VFX Search Opinion Survey Hosting

Run this folder with `server.py` when you want Google-Forms-style response collection.

Required files:
- `index.html`
- `images/*.gif`
- `server.py`
- `benchmark_opinion_survey_cases.json` is included for reference and audit, but the HTML embeds the survey data directly.

Run locally:
- `sudo python3 server.py` on Ubuntu/Linux, or run the shell/PowerShell as administrator on Windows.
- Open `http://127.0.0.1`.
- For local testing, run `python3 server.py`, then open `http://127.0.0.1:8080`.
- The SQLite database is created at `data/survey_responses.sqlite3`.

Run publicly on this PC:
- PowerShell: `./start_public_8080.ps1`
- Batch/cmd: `start_public_8080.bat`
- Ubuntu/Linux: `bash start_public_8080.sh`
- This binds the server to `0.0.0.0:8080`.
- People on the same LAN open `http://YOUR_PC_IP:8080`.
- To reach it from the internet, forward TCP port `8080` on your router to this PC's LAN IP and allow TCP `8080` in Windows Firewall.
- `0.0.0.0` is only the bind address. Reviewers cannot browse to `0.0.0.0`; they need your LAN IP, public IP, or domain name.

Fresh Ubuntu server setup:
- Copy this `Servey WS` folder to the Ubuntu server.
- Create your local config:
  ```bash
  cd "Servey WS"
  cp .env.example .env
  nano .env
  ```
- Run:
  ```bash
  chmod +x setup_fresh_ubuntu.sh
  sudo ./setup_fresh_ubuntu.sh
  ```
- The script installs `python3`, `curl`, and `ca-certificates`, then creates a `vfx-survey.service` systemd service.
- The setup script automatically loads `.env` if it exists.
- `requirements.txt` is included for deployment tooling, but the server currently uses only the Python standard library.
- Check the service:
  ```bash
  systemctl status vfx-survey.service
  journalctl -u vfx-survey.service -f
  ```
- If you enter Cloudflare details during setup, the script also creates a DDNS timer that updates your Cloudflare `A` record every 5 minutes when the server public IP changes.
- For port `8080`, Cloudflare's normal orange-cloud HTTP proxy can be enabled (`CF_PROXIED=true`, the setup default), because Cloudflare supports proxied HTTP on `8080`.
- Users must open `http://your-domain.com:8080` unless you use Cloudflare Tunnel, a redirect, or another reverse proxy on port 80/443.
- If you want Cloudflare proxying without port forwarding and without `:8080` in the URL, use Cloudflare Tunnel instead of DDNS.

Alternative non-interactive Cloudflare DDNS setup without `.env`:
```bash
sudo CF_API_TOKEN="YOUR_TOKEN" \
  CF_ZONE_ID="YOUR_ZONE_ID" \
  CF_RECORD_NAME="survey.example.com" \
  CF_RECORD_TYPE=A \
  CF_PROXIED=true \
  ./setup_fresh_ubuntu.sh
```

Use `CF_RECORD_TYPE=AAAA` instead of `A` if your server should update an IPv6 DNS record.

DDNS service checks:
```bash
systemctl status vfx-survey-cloudflare-ddns.timer
systemctl status vfx-survey-cloudflare-ddns.service
journalctl -u vfx-survey-cloudflare-ddns.service
```

Common DDNS failure checks:
```bash
sudo cat /etc/vfx-survey/cloudflare-ddns.env
sudo /usr/local/bin/vfx-survey-cloudflare-ddns
sudo journalctl -u vfx-survey-cloudflare-ddns.service -n 80 --no-pager
```

Make sure the Cloudflare DNS record already exists:
- `A` record for IPv4, for example `survey.example.com -> 1.2.3.4`.
- `AAAA` record for IPv6, for example `survey.example.com -> 2400:...`.

Clear cache and restart on Ubuntu:
- Stop the old server with `Ctrl+C`.
- Run `find . -type d -name "__pycache__" -prune -exec rm -rf {} +`.
- Start again with `bash start_public_8080.sh`.
- In the browser, use `Ctrl+F5` or open `http://YOUR_SERVER_IP:8080/?v=2`.

Useful endpoints:
- `POST /api/responses` stores one complete survey submission.
- `GET /api/responses` lists saved submissions.
- `GET /api/responses.csv` exports saved case answers as CSV.

Static hosting fallback:
- If hosted on Netlify/GitHub Pages without the Python server, the submit button cannot save to SQLite. Use the Python server for response collection.

Image view: View 2 / 45-degree, using looping GIFs generated from `Unity CLI/VFXData/Frames/*/*_1.png`.
