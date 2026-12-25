#!/usr/bin/env bash
set -euo pipefail
if [[ "$#" != 1 || "$1" == --help ]]; then
  echo "Usage: $0 <Tailscale IPv4 from the Actions summary>"
  exit 0
fi
ip="$1"
python3 - "$ip" <<'PY'
import ipaddress, sys
try:
    address = ipaddress.IPv4Address(sys.argv[1])
    if address not in ipaddress.IPv4Network('100.64.0.0/10'):
        raise ValueError()
except ValueError:
    sys.exit('Use the Mac runner Tailscale IPv4 address (100.64.0.0/10).')
PY
if ! command -v tailscale >/dev/null; then
  echo 'Install Tailscale from https://tailscale.com/download/linux and sign in first.' >&2
  exit 1
fi
tailscale status >/dev/null
if command -v remmina >/dev/null; then
  exec remmina -c "vnc://$ip:15900"
elif command -v vncviewer >/dev/null; then
  exec vncviewer "$ip::15900"
else
  echo 'Install Remmina + its VNC plugin, or TigerVNC Viewer.' >&2
  echo "Connect to $ip:15900 with the VNC_PASSWORD secret you configured." >&2
  exit 1
fi
