#!/usr/bin/env bash
# AAPDC deployment for a shared Ubuntu server.
#
# Public application: http://<server-ip>/aapdc/
# Public API:         http://<server-ip>/aapdc/api/v1
#
# The script owns only AAPDC paths and the aapdc-api service. Existing sites,
# services, databases, certificates, and firewall rules are left untouched.
set -euo pipefail

HOST="${AAPDC_HOST:-187.77.86.146}"
PEM="${AAPDC_PEM:-/home/miki-m/.ssh/hostinger_yene_shop_store}"
PYTHON="${AAPDC_PYTHON:-/opt/aapdc/bin/python3}"
APP_PATH="/aapdc"
INTERNAL_PORT="${AAPDC_INTERNAL_PORT:-8010}"

REMOTE_DIR="/opt/aapdc"
REMOTE_APP="$REMOTE_DIR/app"
DATA_ROOT="$REMOTE_DIR/data"
WEB_ROOT="/var/www/aapdc"
API_SERVICE="aapdc-api"
NGINX_SNIPPET="/etc/nginx/snippets/aapdc-locations.conf"
NGINX_SITE="${AAPDC_NGINX_SITE:-/etc/nginx/sites-available/aapdc-hostinger}"

LOCAL_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$LOCAL_ROOT/backend"
FRONTEND_DIR="$LOCAL_ROOT/frontend"
SSH_USER="${AAPDC_SSH_USER:-root}"
SKIP_BUILD=0
RESTORE_LOCAL_DATA=0
TEMP_FILES=()

step() { printf '\n==> %s\n' "$1"; }
ok() { printf '    ✓ %s\n' "$1"; }
die() { printf '\nerror: %s\n\n' "$1" >&2; exit 1; }

cleanup() {
  local file
  for file in "${TEMP_FILES[@]}"; do
    if [ -e "$file" ]; then
      rm -f -- "$file"
    fi
  done
  return 0
}
trap cleanup EXIT

ssh_run() {
  ssh -i "$PEM" -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new \
    -o ConnectTimeout=15 "${SSH_USER}@${HOST}" "$@"
}

ssh_script() {
  local command="sudo bash -s --" argument quoted
  for argument in "$@"; do
    printf -v quoted '%q' "$argument"
    command+=" $quoted"
  done
  ssh -i "$PEM" -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new \
    -o ConnectTimeout=15 "${SSH_USER}@${HOST}" "$command"
}

ssh_user_script() {
  local command="bash -s --" argument quoted
  for argument in "$@"; do
    printf -v quoted '%q' "$argument"
    command+=" $quoted"
  done
  ssh -i "$PEM" -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new \
    -o ConnectTimeout=15 "${SSH_USER}@${HOST}" "$command"
}

connect() {
  [ -f "$PEM" ] || die "SSH key not found at $PEM (override with AAPDC_PEM)"
  local candidate
  for candidate in "$SSH_USER" ubuntu ec2-user admin debian root; do
    if ssh -i "$PEM" -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new \
      -o ConnectTimeout=10 -o BatchMode=yes "${candidate}@${HOST}" true 2>/dev/null; then
      SSH_USER="$candidate"
      break
    fi
  done
  [ -n "$SSH_USER" ] || die "could not connect to $HOST with $PEM"
}

preflight() {
  step "Preflight"
  local tool
  for tool in ssh rsync npm openssl python3; do
    command -v "$tool" >/dev/null || die "$tool is required locally"
  done
  [ -f "$BACKEND_DIR/.env" ] || die "backend/.env is required"
  [ -s "$BACKEND_DIR/banklytics.db" ] || die "backend/banklytics.db is required for the first deployment"
  [ -f "$BACKEND_DIR/alembic.ini" ] || die "backend source is incomplete"
  [ -f "$FRONTEND_DIR/package-lock.json" ] || die "frontend source is incomplete"
  connect
  ok "connected to $HOST as $SSH_USER"
}

bootstrap_server() {
  step "Preparing isolated AAPDC directories"
  ssh_script "$REMOTE_DIR" "$WEB_ROOT" "$SSH_USER" "$PYTHON" <<'REMOTE'
set -euo pipefail
APP_DIR="$1"
WEB_ROOT="$2"
DEPLOY_USER="$3"
PYTHON="$4"
export DEBIAN_FRONTEND=noninteractive

missing=""
for package in nginx python3 python3-venv python3-pip rsync; do
  dpkg -s "$package" >/dev/null 2>&1 || missing="$missing $package"
done
if [ -n "$missing" ]; then
  apt-get update -qq
  apt-get install -y -qq $missing >/dev/null
fi

"$PYTHON" - <<'PY'
import sys
if sys.version_info < (3, 12):
    raise SystemExit("AAPDC requires Python 3.12 or newer on the server")
PY

mkdir -p "$APP_DIR/app" "$APP_DIR/data/media" "$WEB_ROOT"
chown -R "$DEPLOY_USER:$DEPLOY_USER" "$APP_DIR" "$WEB_ROOT"
chmod 750 "$APP_DIR" "$APP_DIR/data"
chmod 755 "$WEB_ROOT"
systemctl enable --now nginx >/dev/null 2>&1
REMOTE
  ok "server directories ready"
}

upsert_env() {
  local file="$1" key="$2" value="$3" output
  output="$(mktemp)"
  TEMP_FILES+=("$output")
  awk -v key="$key" -v value="$value" '
    BEGIN { found = 0 }
    index($0, key "=") == 1 { print key "=" value; found = 1; next }
    { print }
    END { if (!found) print key "=" value }
  ' "$file" >"$output"
  mv "$output" "$file"
}

configure_environment() {
  step "Configuring production environment"
  local env_file secret
  env_file="$(mktemp)"
  TEMP_FILES+=("$env_file")

  if ssh_run "test -s '$REMOTE_DIR/.env'"; then
    scp -q -i "$PEM" -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new \
      "${SSH_USER}@${HOST}:${REMOTE_DIR}/.env" "$env_file"
  else
    cp "$BACKEND_DIR/.env" "$env_file"
    secret="$(openssl rand -hex 32)"
    upsert_env "$env_file" APP_SECRET "$secret"
  fi

  upsert_env "$env_file" APP_ENV production
  upsert_env "$env_file" API_V1_PREFIX "$APP_PATH/api/v1"
  upsert_env "$env_file" DATABASE_URL "sqlite+aiosqlite:////opt/aapdc/data/banklytics.db"
  upsert_env "$env_file" REDIS_ENABLED false
  upsert_env "$env_file" MEDIA_ROOT "$DATA_ROOT/media"
  upsert_env "$env_file" CORS_ORIGINS "[\"http://$HOST\"]"

  scp -q -i "$PEM" -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new \
    "$env_file" "${SSH_USER}@${HOST}:${REMOTE_DIR}/.env"
  ssh_run "chmod 600 '$REMOTE_DIR/.env'"
  ok "production settings ready; existing secrets preserved"
}

build_frontend() {
  step "Building frontend for $APP_PATH"
  [ -d "$FRONTEND_DIR/node_modules" ] || npm --prefix "$FRONTEND_DIR" ci --no-audit --no-fund
  VITE_BASE_PATH="$APP_PATH/" \
    VITE_API_BASE_URL="$APP_PATH/api/v1" \
    npm --prefix "$FRONTEND_DIR" run build
  [ -f "$FRONTEND_DIR/dist/index.html" ] || die "frontend build produced no index.html"
  grep -q "$APP_PATH/" "$FRONTEND_DIR/dist/index.html" ||
    die "frontend build does not contain the $APP_PATH base path"
  ok "frontend built"
}

ship_application() {
  step "Uploading AAPDC application"
  local transport snapshot
  transport="ssh -i $PEM -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new"

  rsync -az --delete -e "$transport" \
    --exclude .env --exclude .venv --exclude banklytics.db --exclude media \
    --exclude import_artifacts --exclude tests --exclude '.pytest_cache' \
    --exclude '.mypy_cache' --exclude '.ruff_cache' --exclude '__pycache__' \
    "$BACKEND_DIR/" "${SSH_USER}@${HOST}:${REMOTE_APP}/"

  rsync -az --delete -e "$transport" \
    "$FRONTEND_DIR/dist/" "${SSH_USER}@${HOST}:${WEB_ROOT}/"

  # Production data is initialized once. Later deploys never overwrite it.
  if ! ssh_run "test -s '$DATA_ROOT/banklytics.db'"; then
    snapshot="$(mktemp --suffix=.db)"
    TEMP_FILES+=("$snapshot")
    python3 - "$BACKEND_DIR/banklytics.db" "$snapshot" <<'PY'
import sqlite3
import sys

source = sqlite3.connect(sys.argv[1])
target = sqlite3.connect(sys.argv[2])
with target:
    source.backup(target)
source.close()
target.close()
PY
    rsync -az -e "$transport" "$snapshot" \
      "${SSH_USER}@${HOST}:${DATA_ROOT}/banklytics.db.incoming"
    ssh_run "mv '$DATA_ROOT/banklytics.db.incoming' '$DATA_ROOT/banklytics.db' && chmod 600 '$DATA_ROOT/banklytics.db'"
    ok "initial company database copied"
  else
    ok "remote company database preserved"
  fi

  # Upload new local media without deleting any server uploads.
  rsync -az -e "$transport" "$BACKEND_DIR/media/" \
    "${SSH_USER}@${HOST}:${DATA_ROOT}/media/"
  ok "application and media uploaded"
}

install_backend() {
  step "Installing backend and applying migrations"
  ssh_user_script "$REMOTE_DIR" "$PYTHON" <<'REMOTE'
set -euo pipefail
APP_DIR="$1"
PYTHON="$2"
"$PYTHON" -m venv "$APP_DIR/.venv"
"$APP_DIR/.venv/bin/python" -m pip install --quiet --upgrade pip
"$APP_DIR/.venv/bin/python" -m pip install --quiet --editable "$APP_DIR/app"
ln -sfn "$APP_DIR/.env" "$APP_DIR/app/.env"
cd "$APP_DIR/app"
"$APP_DIR/.venv/bin/alembic" upgrade head
"$APP_DIR/.venv/bin/banklytics" seed
REMOTE
  ok "backend installed and migrated"
}

install_service() {
  step "Installing $API_SERVICE service"
  ssh_script "$REMOTE_DIR" "$SSH_USER" "$API_SERVICE" "$INTERNAL_PORT" <<'REMOTE'
set -euo pipefail
APP_DIR="$1"
DEPLOY_USER="$2"
SERVICE="$3"
PORT="$4"

cat >"/etc/systemd/system/$SERVICE.service" <<UNIT
[Unit]
Description=AAPDC banking analytics API
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=$DEPLOY_USER
WorkingDirectory=$APP_DIR/app
Environment=PYTHONUNBUFFERED=1
ExecStart=$APP_DIR/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port $PORT --proxy-headers --forwarded-allow-ips=127.0.0.1
Restart=always
RestartSec=5
UMask=0027
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=full
ProtectHome=true
ReadWritePaths=$APP_DIR/data

[Install]
WantedBy=multi-user.target
UNIT

systemctl daemon-reload
systemctl enable "$SERVICE" >/dev/null 2>&1
systemctl restart "$SERVICE"
REMOTE
  ok "$API_SERVICE restarted on a private loopback port"
}

restore_local_database() {
  step "Restoring the complete local company database"
  local snapshot transport
  snapshot="$(mktemp --suffix=.db)"
  TEMP_FILES+=("$snapshot")
  python3 - "$BACKEND_DIR/banklytics.db" "$snapshot" <<'PY'
import sqlite3
import sys

source = sqlite3.connect(sys.argv[1])
target = sqlite3.connect(sys.argv[2])
with target:
    source.backup(target)
result = target.execute("PRAGMA integrity_check").fetchone()
source.close()
target.close()
if result != ("ok",):
    raise SystemExit(f"Local database integrity check failed: {result}")
PY

  transport="ssh -i $PEM -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new"
  rsync -az -e "$transport" "$snapshot" \
    "${SSH_USER}@${HOST}:${DATA_ROOT}/banklytics.db.restore"

  ssh_script "$REMOTE_DIR" "$SSH_USER" "$API_SERVICE" <<'REMOTE'
set -euo pipefail
APP_DIR="$1"
DEPLOY_USER="$2"
SERVICE="$3"
DATABASE="$APP_DIR/data/banklytics.db"
INCOMING="$APP_DIR/data/banklytics.db.restore"
BACKUP_DIR="$APP_DIR/data/backups"

[ -s "$INCOMING" ] || { echo "staged database is missing" >&2; exit 1; }
mkdir -p "$BACKUP_DIR"
chown "$DEPLOY_USER:$DEPLOY_USER" "$BACKUP_DIR"

restart_service() { systemctl start "$SERVICE" >/dev/null 2>&1 || true; }
trap restart_service EXIT
systemctl stop "$SERVICE"

if [ -s "$DATABASE" ]; then
  timestamp="$(date -u +%Y%m%dT%H%M%SZ)"
  cp --preserve=mode,ownership "$DATABASE" "$BACKUP_DIR/banklytics-before-$timestamp.db"
fi

rm -f "$DATABASE-wal" "$DATABASE-shm"
mv "$INCOMING" "$DATABASE"
chown "$DEPLOY_USER:$DEPLOY_USER" "$DATABASE"
chmod 600 "$DATABASE"

sudo -u "$DEPLOY_USER" python3 - "$DATABASE" <<'PY'
import sqlite3
import sys

connection = sqlite3.connect(sys.argv[1])
result = connection.execute("PRAGMA integrity_check").fetchone()
connection.close()
if result != ("ok",):
    raise SystemExit(f"Restored database integrity check failed: {result}")
PY

sudo -u "$DEPLOY_USER" bash -c "cd '$APP_DIR/app' && '$APP_DIR/.venv/bin/alembic' upgrade head && '$APP_DIR/.venv/bin/banklytics' seed"
systemctl start "$SERVICE"
trap - EXIT
REMOTE
  ok "local database restored; previous server database retained in $DATA_ROOT/backups"
}

configure_nginx() {
  step "Adding $APP_PATH routes to the shared Nginx host"
  ssh_script "$APP_PATH" "$INTERNAL_PORT" "$NGINX_SNIPPET" "$NGINX_SITE" <<'REMOTE'
set -euo pipefail
APP_PATH="$1"
PORT="$2"
SNIPPET="$3"
SITE_OVERRIDE="$4"

cat >"$SNIPPET" <<CONF
location = $APP_PATH {
    return 308 $APP_PATH/;
}

location ^~ $APP_PATH/api/ {
    client_max_body_size 25m;
    proxy_pass http://127.0.0.1:$PORT;
    proxy_http_version 1.1;
    proxy_set_header Host \$host;
    proxy_set_header X-Real-IP \$remote_addr;
    proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto \$scheme;
    proxy_read_timeout 120s;
}

location ^~ $APP_PATH/assets/ {
    root /var/www;
    expires 1y;
    add_header Cache-Control "public, immutable";
}

location = $APP_PATH/index.html {
    root /var/www;
    add_header Cache-Control "no-cache";
}

location ^~ $APP_PATH/ {
    root /var/www;
    try_files \$uri \$uri/ $APP_PATH/index.html;
}
CONF

host_site=""
if [ -n "$SITE_OVERRIDE" ] && [ -f "$SITE_OVERRIDE" ]; then
  host_site="$(readlink -f "$SITE_OVERRIDE")"
elif [ -e /etc/nginx/sites-enabled/default ]; then
  host_site="$(readlink -f /etc/nginx/sites-enabled/default)"
else
  for file in /etc/nginx/sites-enabled/* /etc/nginx/conf.d/*.conf; do
    [ -f "$file" ] || continue
    if grep -Eq 'listen[[:space:]]+[^;]*default_server' "$file"; then
      host_site="$(readlink -f "$file")"
      break
    fi
  done
fi

if [ -n "$host_site" ]; then
  python3 - "$host_site" "$SNIPPET" <<'PY'
import os
import re
import shutil
import sys

path, snippet = sys.argv[1:]
include = f"    include {snippet};\n"
with open(path, encoding="utf-8") as stream:
    lines = stream.readlines()
if any(snippet in line for line in lines):
    raise SystemExit(0)

starts = [i for i, line in enumerate(lines) if re.match(r"^\s*server\s*\{", line)]
if not starts:
    raise SystemExit(f"No server block found in {path}")

chosen = starts[0]
for start in starts:
    depth = 0
    block = []
    for line in lines[start:]:
        depth += line.count("{") - line.count("}")
        block.append(line)
        if depth == 0:
            break
    if "default_server" in "".join(block):
        chosen = start
        break

backup = f"{path}.before-aapdc"
if not os.path.exists(backup):
    shutil.copy2(path, backup)
lines.insert(chosen + 1, include)
temporary = f"{path}.aapdc.tmp"
with open(temporary, "w", encoding="utf-8") as stream:
    stream.writelines(lines)
shutil.copymode(path, temporary)
os.replace(temporary, path)
PY
else
  cat >/etc/nginx/sites-available/aapdc-shared-ip <<CONF
server {
    listen 80 default_server;
    listen [::]:80 default_server;
    server_name _;
    include $SNIPPET;
    location / { return 404; }
}
CONF
  ln -sfn /etc/nginx/sites-available/aapdc-shared-ip /etc/nginx/sites-enabled/aapdc-shared-ip
fi

nginx -t
systemctl reload nginx
REMOTE
  ok "shared Nginx routes installed without replacing other sites"
}

verify() {
  step "Verifying deployment"
  local state internal public_site public_api
  state="$(ssh_run "systemctl is-active '$API_SERVICE'" || true)"
  if [ "$state" != "active" ]; then
    ssh_run "sudo journalctl -u '$API_SERVICE' -n 60 --no-pager" || true
    die "$API_SERVICE is $state"
  fi

  internal="$(ssh_run "curl -sS -o /dev/null -w '%{http_code}' --max-time 15 'http://127.0.0.1:$INTERNAL_PORT$APP_PATH/api/v1/health/ready'" || true)"
  [ "$internal" = "200" ] || die "internal API health check returned $internal"

  public_site="$(curl -sS -o /dev/null -w '%{http_code}' --max-time 15 "http://$HOST$APP_PATH/" || true)"
  public_api="$(curl -sS -o /dev/null -w '%{http_code}' --max-time 15 "http://$HOST$APP_PATH/api/v1/health/ready" || true)"
  [ "$public_site" = "200" ] || die "public frontend returned $public_site"
  [ "$public_api" = "200" ] || die "public API returned $public_api"
  ok "frontend and API are reachable through $APP_PATH"
}

show_summary() {
  printf '\nDeployed: http://%s%s/\n' "$HOST" "$APP_PATH"
  printf 'API base: http://%s%s/api/v1\n' "$HOST" "$APP_PATH"
  printf 'Logs:     ./deploy.sh --logs\n'
  printf 'Status:   ./deploy.sh --status\n\n'
}

case "${1:-}" in
  --logs)
    connect
    ssh_run "sudo journalctl -u '$API_SERVICE' -f --no-pager"
    exit 0
    ;;
  --status)
    connect
    ssh_run "systemctl status '$API_SERVICE' --no-pager -l; sudo nginx -t"
    exit 0
    ;;
  *) ;;
esac

for argument in "$@"; do
  case "$argument" in
    --skip-build) SKIP_BUILD=1 ;;
    --restore-local-data) RESTORE_LOCAL_DATA=1 ;;
    *) die "unknown option: $argument" ;;
  esac
done

preflight
bootstrap_server
configure_environment
if [ "$SKIP_BUILD" -eq 0 ]; then
  build_frontend
else
  [ -f "$FRONTEND_DIR/dist/index.html" ] || die "frontend build is missing"
  grep -q "$APP_PATH/" "$FRONTEND_DIR/dist/index.html" ||
    die "existing frontend build is not configured for $APP_PATH"
fi
ship_application
install_backend
install_service
configure_nginx
if [ "$RESTORE_LOCAL_DATA" -eq 1 ]; then
  restore_local_database
fi
verify
show_summary
