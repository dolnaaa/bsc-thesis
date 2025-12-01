#!/usr/bin/env python3

from typing import Optional, Tuple

import dpkt

import socket


def inet_str(addr_bytes: bytes | None) -> str:
    if not addr_bytes:
        return "?"
    try:
        if len(addr_bytes) == 4:
            return socket.inet_ntop(socket.AF_INET, addr_bytes)
        elif len(addr_bytes) == 16:
            return socket.inet_ntop(socket.AF_INET6, addr_bytes)
    except Exception:
        pass
    return "?"


def parse_packet(
    raw: bytes,
) -> Tuple[
    Optional[str],
    Optional[dict],
    Optional[str],
    Optional[str],
    Optional[int],
    Optional[int],
    Optional[Tuple[int, int]],
]:
    try:
        eth = dpkt.ethernet.Ethernet(raw)
    except Exception:
        return (None, None, None, None, None, None, None)

    # ipv4
    if isinstance(eth.data, dpkt.ip.IP):
        ip = eth.data
        src = inet_str(ip.src)
        dst = inet_str(ip.dst)
        if isinstance(ip.data, dpkt.tcp.TCP):
            tcp = ip.data
            flags = {
                "syn": bool(tcp.flags & dpkt.tcp.TH_SYN),
                "ack": bool(tcp.flags & dpkt.tcp.TH_ACK),
                "fin": bool(tcp.flags & dpkt.tcp.TH_FIN),
                "rst": bool(tcp.flags & dpkt.tcp.TH_RST),
            }
            return ("TCP", flags, src, dst, int(tcp.sport), int(tcp.dport), None)
        elif isinstance(ip.data, dpkt.udp.UDP):
            udp = ip.data
            return ("UDP", None, src, dst, int(udp.sport), int(udp.dport), None)
        elif isinstance(ip.data, dpkt.icmp.ICMP):
            icmp = ip.data
            return ("ICMP", None, src, dst, None, None, (icmp.type, icmp.code))
        else:
            return ("OTHER", None, src, dst, None, None, None)

    # ipv6
    elif isinstance(eth.data, dpkt.ip6.IP6):
        ip6 = eth.data
        src = inet_str(ip6.src)
        dst = inet_str(ip6.dst)
        l4 = ip6.nxt
        if l4 == dpkt.ip.IP_PROTO_TCP and isinstance(ip6.data, dpkt.tcp.TCP):
            tcp = ip6.data
            flags = {
                "syn": bool(tcp.flags & dpkt.tcp.TH_SYN),
                "ack": bool(tcp.flags & dpkt.tcp.TH_ACK),
                "fin": bool(tcp.flags & dpkt.tcp.TH_FIN),
                "rst": bool(tcp.flags & dpkt.tcp.TH_RST),
            }
            return ("TCP", flags, src, dst, int(tcp.sport), int(tcp.dport), None)
        elif l4 == dpkt.ip.IP_PROTO_UDP:
            udp = ip6.data
            sport = (
                int(getattr(udp, "sport", 0) or 0)
                if isinstance(udp, dpkt.udp.UDP)
                else 0
            )
            dport = (
                int(getattr(udp, "dport", 0) or 0)
                if isinstance(udp, dpkt.udp.UDP)
                else 0
            )
            return (
                "UDP",
                None,
                src,
                dst,
                sport if sport else None,
                dport if dport else None,
                None,
            )
        elif l4 == dpkt.ip.IP_PROTO_ICMP6:
            icmp = ip6.data
            return ("ICMP", None, src, dst, None, None, (icmp.type, icmp.code))
        else:
            return ("OTHER", None, src, dst, None, None, None)

    else:
        return ("OTHER", None, None, None, None, None, None)
