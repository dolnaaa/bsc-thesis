#!/usr/bin/env bash
set -euo pipefail
NS="${NS:-ns1}"
HOST_IF="${HOST_IF:-veth0}"

# Tear down optional mirroring rules if they were set up
STATE_FILE="/tmp/devnet-mirror.state"
if [[ -f "$STATE_FILE" ]]; then
  mapfile -t LINES < "$STATE_FILE"
  MIRROR_IF="${LINES[0]}"
  NS_IP_ADDR="${LINES[1]}"

  sudo iptables -t mangle -D PREROUTING -i "$MIRROR_IF" -j TEE --gateway "$NS_IP_ADDR" 2>/dev/null || true
  sudo iptables -t mangle -D OUTPUT -o "$MIRROR_IF" -j TEE --gateway "$NS_IP_ADDR" 2>/dev/null || true

  rm -f "$STATE_FILE"
fi

sudo ip link del "$HOST_IF" 2>/dev/null || true
sudo ip netns del "$NS" 2>/dev/null || true
echo "Teardown complete."
