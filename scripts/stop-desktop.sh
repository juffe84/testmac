#!/usr/bin/env bash
set -uo pipefail
# Best-effort cleanup also runs after setup failure or workflow cancellation.
[[ "$(uname -s)" == Darwin && "${GITHUB_ACTIONS:-}" == true && "${RUNNER_ENVIRONMENT:-}" == github-hosted ]] || exit 0
state="${RUNNER_TEMP:?}/testmac"
kickstart=/System/Library/CoreServices/RemoteManagement/ARDAgent.app/Contents/Resources/kickstart
if [[ -f "$state/tailscale-bin" ]]; then
  ts=$(cat "$state/tailscale-bin")
  sudo "$ts" serve --tcp=15900 off >/dev/null 2>&1 || true
fi
if [[ -x "$kickstart" ]]; then
  sudo "$kickstart" -deactivate -stop >/dev/null 2>&1 || true
fi
sudo /bin/launchctl disable system/com.apple.screensharing 2>/dev/null || true
sudo /bin/launchctl bootout system/com.apple.screensharing 2>/dev/null || true
if [[ -f "$state/caffeinate.pid" ]]; then
  pid=$(cat "$state/caffeinate.pid")
  [[ "$pid" =~ ^[0-9]+$ ]] && kill "$pid" 2>/dev/null || true
fi
# Retain the block if deactivation failed; the entire hosted VM is discarded.
# Tailscale action's post-step logs out and removes its ephemeral node.
echo 'Desktop cleanup requested. GitHub discards the hosted VM at job completion.'
