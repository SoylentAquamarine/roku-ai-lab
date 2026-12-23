#!/bin/bash
# Install or update roku-ai-hub on a Linux box with systemd. Tested on Arch Linux.
#   sudo bash hub/linux/install.sh
# Options (environment variables):
#   HUB_BASE=/srv/roku-ai-hub   where it lives (config, state, web files)
#   HUB_NAME=roku               prefix for the systemd services (roku-hub, roku-browser, roku-status, ...)
#   HUB_USER=$SUDO_USER         the user the services run as
#   HUB_CONFIG=path             a config.json to install (otherwise an existing one is kept, or the example is copied)
#   NO_BROWSER=1                skip the remote web browser (no Playwright/Chromium download, ~150 MB)
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "Run with sudo."; exit 1; }
SRC=$(cd "$(dirname "$0")/.." && pwd)
B=${HUB_BASE:-/srv/roku-ai-hub}
N=${HUB_NAME:-roku}
U=${HUB_USER:-${SUDO_USER:-root}}
echo "Installing roku-ai-hub to $B (services: $N-*, user: $U)"

mkdir -p "$B/bin" "$B/actions" "$B/state/ups" "$B/www/roku" "$B/www/setup" "$B/www/play" "$B/www/cards"
cp "$SRC"/*.py "$SRC"/ups/*.py "$SRC"/browser/*.py "$B/bin/"
cp "$SRC"/actions/* "$B/actions/"
cp "$SRC"/web/setup/* "$B/www/setup/"
cp "$SRC"/web/play/* "$B/www/play/"
cp -r "$SRC"/web/cards/. "$B/www/cards/"
mkdir -p "$B/www/sounds"; cp "$SRC"/web/sounds/*.wav "$B/www/sounds/"
# The TV screens: packaged as a component library that the Roku AI Hub app downloads from the hub
python3 "$SRC/build_lib.py" "$SRC/../channels/roku-ai-ui" "$B/www/roku" "$SRC/../channels/roku-ai-shell"
if [ -n "${HUB_CONFIG:-}" ]; then cp "$HUB_CONFIG" "$B/config.json"
elif [ ! -f "$B/config.json" ]; then cp "$SRC/config.example.json" "$B/config.json"; echo "Edit $B/config.json (or open http://THIS_BOX:8090/setup/)"; fi

PY=/usr/bin/python3
if [ -z "${NO_BROWSER:-}" ]; then
  [ -x "$B/venv/bin/python" ] || python3 -m venv "$B/venv"
  "$B/venv/bin/pip" install -q --upgrade pip -r "$SRC/requirements.txt"
  PLAYWRIGHT_BROWSERS_PATH="$B/pw-browsers" "$B/venv/bin/playwright" install chromium >/dev/null
  # Chromium's system libraries (Debian/Ubuntu can use: $B/venv/bin/playwright install-deps chromium)
  command -v pacman >/dev/null && pacman -S --needed --noconfirm nss atk at-spi2-core libcups libdrm libxkbcommon \
      libxcomposite libxdamage libxrandr mesa pango cairo alsa-lib >/dev/null || true
fi
chown -R "$U:$U" "$B"

for t in "$SRC"/linux/systemd/*.in; do
  name=$(basename "$t" .in); name=${name/NAME/$N}
  [ -n "${NO_BROWSER:-}" ] && [[ $name == *browser* ]] && continue
  sed -e "s#@BASE@#$B#g" -e "s#@USER@#$U#g" -e "s#@NAME@#$N#g" -e "s#@PY@#$PY#g" "$t" > "/etc/systemd/system/$name"
done
systemctl daemon-reload
units="$N-hub.service $N-status.timer $N-ups.timer $N-preview.timer"
[ -z "${NO_BROWSER:-}" ] && units="$units $N-browser.service"
systemctl enable --now $units
systemctl restart "$N-hub.service"
[ -z "${NO_BROWSER:-}" ] && systemctl restart "$N-browser.service"
systemctl start "$N-status.service" || true
IP=$(ip -4 route get 1.1.1.1 2>/dev/null | awk '{for (i=1;i<NF;i++) if ($i=="src") print $(i+1)}')
echo "Done. Setup page: http://${IP:-THIS_BOX}:8090/setup/   (on the TV, the Roku AI Hub app asks for ${IP:-THIS_BOX}:8090)"
echo "Optional: $N-lid.service keeps a laptop running with the lid closed; $N-morning.timer runs actions/morning.py."
