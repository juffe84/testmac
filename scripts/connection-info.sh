#!/usr/bin/env bash
set -euo pipefail
state="${RUNNER_TEMP:?}/testmac"
[[ -f "$state/username" ]] || { echo '::error::Desktop setup did not finish.'; exit 1; }
ts=$(cat "$state/tailscale-bin")
ip=$(sudo "$ts" ip -4 | head -n 1)
user=$(cat "$state/username")
[[ "$ip" =~ ^100\.[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo '::error::No Tailscale IPv4 address.'; exit 1; }
{
  echo '## macOS desktop is listening'
  echo
  echo "- Connect from Remmina (VNC): **$ip:15900**"
  echo '- VNC password: the value you configured in `VNC_PASSWORD` (not printed here).'
  echo "- If the macOS login screen appears, use account **$user** and your \`MACOS_PASSWORD\`."
  echo '- Linux: `tailscale status`, then `nc -vz '"$ip"' 15900`.'
  echo '- Stop with **Cancel workflow**. The session also expires automatically.'
  echo '- A listening port does not prove that the GUI/control permissions work: verify both after connecting.'
} | tee -a "${GITHUB_STEP_SUMMARY:?}"
