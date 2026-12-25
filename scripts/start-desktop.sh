#!/usr/bin/env bash
set -euo pipefail
# Do not enable shell tracing here: this script handles GitHub secrets.
if [[ "$(uname -s)" != Darwin || "${GITHUB_ACTIONS:-}" != true || "${RUNNER_ENVIRONMENT:-}" != github-hosted ]]; then
  echo '::error::Desktop setup is restricted to a GitHub-hosted macOS runner.' >&2
  exit 1
fi
: "${RUNNER_TEMP:?}" "${MACOS_PASSWORD:?}" "${VNC_PASSWORD:?}"
state="$RUNNER_TEMP/testmac"
mkdir -p "$state"
chmod 700 "$state"
kickstart=/System/Library/CoreServices/RemoteManagement/ARDAgent.app/Contents/Resources/kickstart
[[ -x "$kickstart" ]] || { echo '::error::Apple Remote Desktop tools are unavailable.'; exit 1; }

# Protect native VNC before enabling it. Traffic reaches it through loopback
# from Tailscale Serve; the physical interfaces must not expose TCP/5900.
rules=$(sudo /sbin/pfctl -sr 2>/dev/null)
if ! printf '%s\n' "$rules" | grep -Fq 'anchor "com.apple/*"'; then
  if [[ -n "$rules" ]]; then
    echo '::error::An unexpected PF ruleset is active; refusing to overwrite it.' >&2
    exit 1
  fi
  sudo /sbin/pfctl -f /etc/pf.conf
fi
sudo /sbin/pfctl -sr 2>/dev/null | grep -Fq 'anchor "com.apple/*"' || {
  echo '::error::The Apple PF anchor is unavailable; VNC was not enabled.' >&2; exit 1;
}
cat > "$state/vnc.pf" <<'PF'
pass in quick on lo0 proto tcp from any to any port 5900
block drop in quick proto tcp from any to any port 5900
PF
sudo /sbin/pfctl -n -a com.apple/000.testmac -f "$state/vnc.pf"
sudo /sbin/pfctl -a com.apple/000.testmac -f "$state/vnc.pf"
# Keep the PF enable reference until this disposable VM is discarded.
sudo /sbin/pfctl -E > "$state/pf-enable.log" 2>&1

# A password for the existing disposable desktop account, not a persistent Mac.
desktop_user=$(id -un)
sudo /usr/bin/dscl . -passwd "/Users/$desktop_user" "$MACOS_PASSWORD" >/dev/null
printf '%s\n' "$desktop_user" > "$state/username"

# GitHub images pre-grant the runner Full Disk Access, but modern macOS also
# needs explicit authorization for the Apple screen-sharing agent itself.
sudo env GITHUB_ACTIONS=true RUNNER_ENVIRONMENT=github-hosted /usr/bin/python3 scripts/configure-tcc.py
sudo /usr/bin/killall tccd 2>/dev/null || true
sudo "$kickstart" -configure -allowAccessFor -specifiedUsers
sudo "$kickstart" -activate -configure -access -on -users "$desktop_user" -privs -all -restart -agent
sudo "$kickstart" -configure -clientopts -setvnclegacy -vnclegacy yes -setvncpw -vncpw "$VNC_PASSWORD" >/dev/null
sudo /bin/launchctl enable system/com.apple.screensharing
if ! sudo /bin/launchctl kickstart -k system/com.apple.screensharing; then
  sudo /bin/launchctl bootstrap system /System/Library/LaunchDaemons/com.apple.screensharing.plist
  sudo /bin/launchctl kickstart -k system/com.apple.screensharing
fi
/usr/bin/caffeinate -dimsu > /dev/null 2>&1 &
printf '%s\n' "$!" > "$state/caffeinate.pid"

# Verify an actual RFB greeting rather than accepting a successful launchctl.
python3 - <<'PY'
import socket, time
for attempt in range(30):
    try:
        with socket.create_connection(('127.0.0.1', 5900), timeout=2) as connection:
            greeting = connection.recv(12)
        if greeting.startswith(b'RFB '):
            print('Native VNC returned an RFB protocol greeting.')
            break
    except OSError:
        pass
    time.sleep(1)
else:
    raise SystemExit('Native VNC did not become ready; inspect macOS permissions and the runner image.')
PY

# Userspace Tailscale needs an explicit inbound Serve mapping. This is private
# Serve, never Funnel; PF prevents reaching the native port from outside lo0.
ts=$(command -v tailscale)
printf '%s\n' "$ts" > "$state/tailscale-bin"
sudo "$ts" serve --bg --tcp=15900 tcp://127.0.0.1:5900
sudo "$ts" serve status
