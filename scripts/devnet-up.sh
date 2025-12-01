#!/usr/bin/env bash
set -euo pipefail

# Simple veth + netns test environment
# Host: $HOST_IF (default veth0) at $HOST_IP (default 10.10.0.1/24)
# Netns: $NS ($NS_IF) at $NS_IP (default 10.10.0.2/24)

NS="${NS:-ns1}"
HOST_IF="${HOST_IF:-veth0}"
NS_IF="${NS_IF:-veth1}"
HOST_IP="${HOST_IP:-10.10.0.1/24}"
NS_IP="${NS_IP:-10.10.0.2/24}"

# Optional: mirror a real interface's traffic into the veth pair
MIRROR_IF=""

if [[ $# -gt 0 ]]; then
  case "$1" in
    --mirror)
      if [[ $# -lt 2 ]]; then
        echo "Usage: $0 [--mirror IFACE]" >&2
        exit 1
      fi
      MIRROR_IF="$2"
      shift 2
      ;;
    *)
      echo "Unknown argument: $1" >&2
      echo "Usage: $0 [--mirror IFACE]" >&2
      exit 1
      ;;
  esac
fi

# Clean up if already present (ignore errors)
sudo ip link del "$HOST_IF" 2>/dev/null || true
sudo ip netns del "$NS" 2>/dev/null || true

# Create namespace and veth pair
sudo ip netns add "$NS"
sudo ip link add "$HOST_IF" type veth peer name "$NS_IF"
sudo ip link set "$NS_IF" netns "$NS"

# Configure host end
sudo ip addr add "$HOST_IP" dev "$HOST_IF" || true
sudo ip link set "$HOST_IF" up

# Configure namespace end
sudo ip netns exec "$NS" ip addr add "$NS_IP" dev "$NS_IF" || true
sudo ip netns exec "$NS" ip link set lo up
sudo ip netns exec "$NS" ip link set "$NS_IF" up

HOST_SHOW=$(sudo ip addr show "$HOST_IF" | awk '/inet /{print $2}')
NS_SHOW=$(sudo ip netns exec "$NS" ip addr show "$NS_IF" | awk '/inet /{print $2}')

echo "Created veth: host $HOST_IF=$HOST_SHOW <-> $NS:$NS_IF=$NS_SHOW"

# If requested, mirror traffic from a real interface into the veth link
if [[ -n "$MIRROR_IF" ]]; then
  NS_IP_ADDR="${NS_IP%/*}"
  STATE_FILE="/tmp/devnet-mirror.state"

  echo "$MIRROR_IF" > "$STATE_FILE"
  echo "$NS_IP_ADDR" >> "$STATE_FILE"

  echo "Enabling traffic mirroring from $MIRROR_IF to $HOST_IF via $NS_IP_ADDR"

  # Duplicate incoming packets on MIRROR_IF
  sudo iptables -t mangle -A PREROUTING -i "$MIRROR_IF" -j TEE --gateway "$NS_IP_ADDR"
  # Duplicate outgoing packets on MIRROR_IF
  sudo iptables -t mangle -A OUTPUT -o "$MIRROR_IF" -j TEE --gateway "$NS_IP_ADDR"

  echo "Mirroring enabled. Real traffic on $MIRROR_IF will also appear on $HOST_IF."
fi
