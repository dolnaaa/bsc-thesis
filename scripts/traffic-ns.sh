#!/usr/bin/env bash
set -euo pipefail
NS="${NS:-ns1}"
HOST_IP="${HOST_IP:-10.10.0.1}"
MODE="${1:-}"

if [[ -z "$MODE" ]]; then
  echo "Usage: $0 {ping|tcp|udp}"
  exit 1
fi

case "$MODE" in
  ping)
    sudo ip netns exec "$NS" ping -c 5 "$HOST_IP"
    ;;
  tcp)
    sudo ip netns exec "$NS" nping --tcp -p 80 -c 200 --rate 200 --flags syn "$HOST_IP"
    ;;
  udp)
    sudo ip netns exec "$NS" nping --udp -p 9999 -c 1000 --rate 1000 "$HOST_IP"
    ;;
  *)
    echo "Unknown mode: $MODE"
    exit 1
    ;;
esac
