#!/usr/bin/env bash
set -euo pipefail

# Fresh Ubuntu setup for the VFX Search Opinion Survey.
#
# What this installs/configures:
# - python3/curl/ca-certificates
# - a systemd service for server.py
# - optional Cloudflare DDNS systemd timer so a Cloudflare A record follows this server's public IP
#
# Run from this folder on Ubuntu:
#   chmod +x setup_fresh_ubuntu.sh
#   sudo ./setup_fresh_ubuntu.sh
#
# Easier setup:
#   cp .env.example .env
#   nano .env
#   sudo ./setup_fresh_ubuntu.sh
#
# Optional one-shot non-interactive Cloudflare setup:
#   sudo CF_API_TOKEN=... CF_ZONE_ID=... CF_RECORD_NAME=survey.example.com CF_RECORD_TYPE=A ./setup_fresh_ubuntu.sh
#
# If CF_RECORD_ID is not provided, the DDNS script will resolve it from CF_RECORD_NAME.
# Use CF_RECORD_TYPE=AAAA for IPv6. Default is A for IPv4.

INSTALL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

load_local_env() {
  local env_file="${INSTALL_DIR}/.env"
  if [[ -f "$env_file" ]]; then
    echo "Loading config from ${env_file}"
    set -a
    # shellcheck disable=SC1090
    source "$env_file"
    set +a
  fi
}

load_local_env

SURVEY_HOST="${SURVEY_HOST:-0.0.0.0}"
SURVEY_PORT="${SURVEY_PORT:-8080}"
SERVICE_NAME="${SERVICE_NAME:-vfx-survey}"
RUN_USER="${SUDO_USER:-$(id -un)}"
RUN_GROUP="$(id -gn "$RUN_USER")"
CONFIG_DIR="/etc/${SERVICE_NAME}"
DDNS_ENV="${CONFIG_DIR}/cloudflare-ddns.env"
DDNS_SCRIPT="/usr/local/bin/${SERVICE_NAME}-cloudflare-ddns"
SURVEY_RUNNER="/usr/local/bin/${SERVICE_NAME}-run"

require_root() {
  if [[ "$(id -u)" -ne 0 ]]; then
    echo "Please run with sudo:"
    echo "  sudo ./setup_fresh_ubuntu.sh"
    exit 1
  fi
}

ask_default() {
  local prompt="$1"
  local default_value="$2"
  local result
  read -r -p "${prompt} [${default_value}]: " result
  echo "${result:-$default_value}"
}

ask_secret() {
  local prompt="$1"
  local result
  read -r -s -p "${prompt}: " result
  echo
  echo "$result"
}

install_packages() {
  echo "Installing Ubuntu packages..."
  apt-get update
  DEBIAN_FRONTEND=noninteractive apt-get install -y python3 curl ca-certificates
}

prepare_survey_folder() {
  echo "Preparing survey folder..."
  install -d -o "$RUN_USER" -g "$RUN_GROUP" "${INSTALL_DIR}/data"
  chmod +x "${INSTALL_DIR}/start_public_8080.sh" || true
  chown -R "$RUN_USER:$RUN_GROUP" "${INSTALL_DIR}/data"
}

install_survey_service() {
  echo "Installing systemd service: ${SERVICE_NAME}.service"
  cat >"$SURVEY_RUNNER" <<EOF
#!/usr/bin/env bash
set -euo pipefail
cd '${INSTALL_DIR}'
exec /usr/bin/python3 -B server.py
EOF
  chmod 0755 "$SURVEY_RUNNER"

  cat >"/etc/systemd/system/${SERVICE_NAME}.service" <<EOF
[Unit]
Description=VFX Search Opinion Survey
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=${RUN_USER}
Group=${RUN_GROUP}
Environment=SURVEY_HOST=${SURVEY_HOST}
Environment=SURVEY_PORT=${SURVEY_PORT}
ExecStart=${SURVEY_RUNNER}
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

  systemctl daemon-reload
  systemctl enable --now "${SERVICE_NAME}.service"
}

open_firewall_if_active() {
  if command -v ufw >/dev/null 2>&1 && ufw status | grep -qi "Status: active"; then
    echo "UFW is active; allowing TCP ${SURVEY_PORT}."
    ufw allow "${SURVEY_PORT}/tcp"
  else
    echo "UFW is not active or not installed; skipping firewall changes."
  fi
}

write_cloudflare_env() {
  install -d -m 0750 "$CONFIG_DIR"

  local token="${CF_API_TOKEN:-}"
  local zone_id="${CF_ZONE_ID:-}"
  local record_id="${CF_RECORD_ID:-}"
  local record_name="${CF_RECORD_NAME:-}"
  local record_type="${CF_RECORD_TYPE:-A}"
  local proxied="${CF_PROXIED:-true}"
  local ttl="${CF_TTL:-1}"

  if [[ -z "$token" || -z "$zone_id" || -z "$record_name" ]]; then
    echo
    echo "Cloudflare DDNS keeps your DNS A record updated when this server's public IP changes."
    echo "Leave API token empty to skip Cloudflare DDNS setup."
    token="$(ask_secret "Cloudflare API token with DNS Write permission")"
    if [[ -z "$token" ]]; then
      echo "Skipping Cloudflare DDNS."
      return 1
    fi
    zone_id="$(ask_default "Cloudflare Zone ID" "$zone_id")"
    record_name="$(ask_default "DNS record name, for example survey.example.com" "$record_name")"
    record_type="$(ask_default "DNS record type: A for IPv4, AAAA for IPv6" "$record_type")"
    record_id="$(ask_default "DNS Record ID, optional" "$record_id")"
    proxied="$(ask_default "Proxy through Cloudflare? true/false" "$proxied")"
    ttl="$(ask_default "DNS TTL, use 1 for Cloudflare automatic" "$ttl")"
  fi

  record_type="$(echo "$record_type" | tr '[:lower:]' '[:upper:]')"
  if [[ "$record_type" != "A" && "$record_type" != "AAAA" ]]; then
    echo "CF_RECORD_TYPE must be A or AAAA."
    return 1
  fi

  cat >"$DDNS_ENV" <<EOF
CF_API_TOKEN='${token}'
CF_ZONE_ID='${zone_id}'
CF_RECORD_ID='${record_id}'
CF_RECORD_NAME='${record_name}'
CF_RECORD_TYPE='${record_type}'
CF_PROXIED='${proxied}'
CF_TTL='${ttl}'
EOF
  chmod 0600 "$DDNS_ENV"
}

install_cloudflare_ddns() {
  echo "Installing Cloudflare DDNS helper..."
  cat >"$DDNS_SCRIPT" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail

SERVICE_NAME="${SERVICE_NAME:-vfx-survey}"
ENV_FILE="/etc/${SERVICE_NAME}/cloudflare-ddns.env"
STATE_FILE="/var/lib/${SERVICE_NAME}/current-public-ip"

if [[ ! -f "$ENV_FILE" ]]; then
  echo "Missing $ENV_FILE"
  exit 1
fi

# shellcheck disable=SC1090
source "$ENV_FILE"

: "${CF_API_TOKEN:?CF_API_TOKEN is required}"
: "${CF_ZONE_ID:?CF_ZONE_ID is required}"
: "${CF_RECORD_NAME:?CF_RECORD_NAME is required}"
CF_RECORD_TYPE="${CF_RECORD_TYPE:-A}"
CF_RECORD_TYPE="$(echo "$CF_RECORD_TYPE" | tr '[:lower:]' '[:upper:]')"
if [[ "$CF_RECORD_TYPE" != "A" && "$CF_RECORD_TYPE" != "AAAA" ]]; then
  echo "CF_RECORD_TYPE must be A or AAAA."
  exit 1
fi

api() {
  curl --http1.1 -fsS \
    -H "Authorization: Bearer ${CF_API_TOKEN}" \
    -H "Content-Type: application/json" \
    "$@"
}

if [[ "$CF_RECORD_TYPE" == "AAAA" ]]; then
  echo "Detecting public IPv6..."
  NEW_IP="$(curl -6 -fsS https://api64.ipify.org)"
else
  echo "Detecting public IPv4..."
  NEW_IP="$(curl -4 -fsS https://api.ipify.org)"
fi
if [[ -z "$NEW_IP" ]]; then
  echo "Could not detect public IP for ${CF_RECORD_TYPE}."
  exit 1
fi

mkdir -p "$(dirname "$STATE_FILE")"
STATE_FILE="${STATE_FILE}-${CF_RECORD_TYPE}"
OLD_IP="$(cat "$STATE_FILE" 2>/dev/null || true)"
if [[ "$NEW_IP" == "$OLD_IP" ]]; then
  echo "Public IP unchanged: $NEW_IP"
  exit 0
fi

record_id="${CF_RECORD_ID:-}"
if [[ -z "$record_id" ]]; then
  echo "Looking up Cloudflare ${CF_RECORD_TYPE} record id for ${CF_RECORD_NAME}..."
  lookup_json="$(api --get "https://api.cloudflare.com/client/v4/zones/${CF_ZONE_ID}/dns_records" \
    --data-urlencode "type=${CF_RECORD_TYPE}" \
    --data-urlencode "name=${CF_RECORD_NAME}")"
  record_id="$(python3 -c 'import json,sys; data=json.load(sys.stdin); rows=data.get("result", []); print(rows[0]["id"] if rows else "")' <<<"$lookup_json")"
fi

if [[ -z "$record_id" ]]; then
  echo "Could not find ${CF_RECORD_TYPE} record for ${CF_RECORD_NAME}. Create it once in Cloudflare, then rerun setup."
  exit 1
fi

export CF_RECORD_NAME CF_RECORD_TYPE CF_PROXIED CF_TTL NEW_IP
payload="$(python3 -c 'import json,os; print(json.dumps({
  "type": os.environ["CF_RECORD_TYPE"],
  "name": os.environ["CF_RECORD_NAME"],
  "content": os.environ["NEW_IP"],
  "ttl": int(os.environ.get("CF_TTL") or "1"),
  "proxied": (os.environ.get("CF_PROXIED", "true").lower() == "true"),
}))')"

echo "Updating Cloudflare ${CF_RECORD_TYPE} record ${CF_RECORD_NAME} -> ${NEW_IP}..."
response_file="$(mktemp)"
http_code="$(curl --http1.1 -sS -o "$response_file" -w "%{http_code}" \
  -X PATCH "https://api.cloudflare.com/client/v4/zones/${CF_ZONE_ID}/dns_records/${record_id}" \
  -H "Authorization: Bearer ${CF_API_TOKEN}" \
  -H "Content-Type: application/json" \
  --data "$payload")"
if [[ "$http_code" -lt 200 || "$http_code" -ge 300 ]]; then
  echo "Cloudflare API update failed with HTTP ${http_code}:"
  cat "$response_file"
  rm -f "$response_file"
  exit 1
fi
rm -f "$response_file"
echo "$NEW_IP" >"$STATE_FILE"
echo "Updated ${CF_RECORD_NAME} ${CF_RECORD_TYPE} -> ${NEW_IP}"
EOF
  chmod 0755 "$DDNS_SCRIPT"

  cat >"/etc/systemd/system/${SERVICE_NAME}-cloudflare-ddns.service" <<EOF
[Unit]
Description=Update Cloudflare DNS for VFX Survey
Wants=network-online.target
After=network-online.target

[Service]
Type=oneshot
Environment=SERVICE_NAME=${SERVICE_NAME}
ExecStart=${DDNS_SCRIPT}
EOF

  cat >"/etc/systemd/system/${SERVICE_NAME}-cloudflare-ddns.timer" <<EOF
[Unit]
Description=Run Cloudflare DDNS update for VFX Survey every 5 minutes

[Timer]
OnBootSec=30
OnUnitActiveSec=5min
Unit=${SERVICE_NAME}-cloudflare-ddns.service

[Install]
WantedBy=timers.target
EOF

  systemctl daemon-reload
  systemctl enable --now "${SERVICE_NAME}-cloudflare-ddns.timer"
  systemctl start "${SERVICE_NAME}-cloudflare-ddns.service" || true
}

print_summary() {
  local public_ip
  local port_suffix
  public_ip="$(curl -fsS https://api.ipify.org 2>/dev/null || true)"
  if [[ "$SURVEY_PORT" == "80" ]]; then
    port_suffix=""
  else
    port_suffix=":${SURVEY_PORT}"
  fi

  echo
  echo "Setup complete."
  echo "Survey service:"
  echo "  systemctl status ${SERVICE_NAME}.service"
  echo "  journalctl -u ${SERVICE_NAME}.service -f"
  echo
  echo "Local/LAN URL:"
  echo "  http://SERVER_LAN_IP${port_suffix}"
  if [[ -n "$public_ip" ]]; then
    echo
    echo "Current public IP URL:"
    echo "  http://${public_ip}${port_suffix}"
  fi
  if [[ -f "$DDNS_ENV" ]]; then
    # shellcheck disable=SC1090
    source "$DDNS_ENV"
    echo
    echo "Cloudflare DNS name:"
    echo "  http://${CF_RECORD_NAME}${port_suffix}"
  fi
}

main() {
  require_root
  install_packages
  prepare_survey_folder
  install_survey_service
  open_firewall_if_active

  if write_cloudflare_env; then
    install_cloudflare_ddns
  fi

  print_summary
}

main "$@"
