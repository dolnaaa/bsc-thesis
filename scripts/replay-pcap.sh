#!/usr/bin/env bash
set -euo pipefail
IFACE="${1:-}"
PCAP="${2:-}"

if [[ -z "$IFACE" || -z "$PCAP" ]]; then
  echo "Usage: $0 <host_iface> <pcap_file>"
  echo "Example: $0 veth0 samples/some.pcap"
  exit 1
fi

if [[ ! -f "$PCAP" ]]; then
  echo "PCAP not found: $PCAP" >&2
  exit 2
fi

sudo tcpreplay -i "$IFACE" "$PCAP"
