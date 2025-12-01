#!/usr/bin/env python3

import collections
from typing import Dict, Optional, Tuple, List

TS_FIELDNAMES: List[str] = [
    # interval window
    "interval",
    "t_start",
    "t_end",
    # primary counters
    "pkts",
    "bytes",
    "pps",
    "bps",
    "avg_pkt_size",
    # L4 breakdown
    "tcp_pkts",
    "udp_pkts",
    "icmp_pkts",
    "other_l4_pkts",
    "tcp_ratio",
    "udp_ratio",
    "icmp_ratio",
    # TCP flags and ratios
    "syn_pkts",
    "ack_pkts",
    "fin_pkts",
    "rst_pkts",
    "syn_fin_ratio",
    # ICMP insights
    "icmp_echo_req",
    "icmp_unreach",
    # ippair- & flow-like metrics
    "active_flows",
    "active_src_ips",
    "active_dst_ips",
    "unique_dst_ports",
    "avg_pkts_per_flow",
    "avg_bytes_per_flow",
    "avg_flow_duration",
    "syn_per_flow",
    "ack_per_flow",
    "distinct_ip_pairs",
]


class RollingMetrics:
    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.pkts = 0
        self.bytes = 0
        self.tcp = 0
        self.udp = 0
        self.icmp = 0
        self.other_l4 = 0
        self.syn = 0
        self.ack = 0
        self.fin = 0
        self.rst = 0
        self.icmp_echo_req = 0
        self.icmp_unreach = 0
        self.src_counter = collections.Counter()
        self.dst_port_counter = collections.Counter()
        self._ip_pairs: Dict[Tuple[str, str], Dict[str, int]] = {}
        self._flows: Dict[Tuple[str, int, str, int, str], Dict[str, int]] = {}

    def _bump(
        self,
        bucket: Dict,
        key: Tuple,
        length: int,
        l4: Optional[str],
        flags: Optional[Dict[str, bool]],
        icmp_info: Optional[Tuple[int, int]],
        ts: float,
    ) -> None:
        c = bucket.get(key)
        if c is None:
            c = bucket[key] = {
                "pkts": 0,
                "bytes": 0,
                "tcp": 0,
                "udp": 0,
                "icmp": 0,
                "other_l4": 0,
                "syn": 0,
                "ack": 0,
                "fin": 0,
                "rst": 0,
                "icmp_echo_req": 0,
                "icmp_unreach": 0,
                "first_ts": ts,
                "last_ts": ts,
            }
        else:
            if "last_ts" in c:
                if ts > c["last_ts"]:
                    c["last_ts"] = ts
        c["pkts"] += 1
        c["bytes"] += length
        if l4 == "TCP":
            c["tcp"] += 1
        elif l4 == "UDP":
            c["udp"] += 1
        elif l4 == "ICMP":
            c["icmp"] += 1
        else:
            c["other_l4"] += 1

        if flags:
            if flags.get("syn"):
                c["syn"] += 1
            if flags.get("ack"):
                c["ack"] += 1
            if flags.get("fin"):
                c["fin"] += 1
            if flags.get("rst"):
                c["rst"] += 1

        if icmp_info:
            if icmp_info[0] == 8:  # echo request
                c["icmp_echo_req"] += 1
            elif icmp_info[0] == 3:  # destination unreachable
                c["icmp_unreach"] += 1

    def add(
        self,
        length: int,
        l4: Optional[str],
        flags: Optional[Dict[str, bool]],
        src_ip: Optional[str],
        dst_ip: Optional[str],
        src_port: Optional[int],
        dst_port: Optional[int],
        icmp_info: Optional[Tuple[int, int]],
        ts: Optional[float] = None,
    ) -> None:
        self.pkts += 1
        self.bytes += length

        if l4 == "TCP":
            self.tcp += 1
        elif l4 == "UDP":
            self.udp += 1
        elif l4 == "ICMP":
            self.icmp += 1
        else:
            self.other_l4 += 1

        if flags:
            if flags.get("syn"):
                self.syn += 1
            if flags.get("ack"):
                self.ack += 1
            if flags.get("fin"):
                self.fin += 1
            if flags.get("rst"):
                self.rst += 1

        if icmp_info:
            if icmp_info[0] == 8:  # echo request
                self.icmp_echo_req += 1
            elif icmp_info[0] == 3:  # destination unreachable
                self.icmp_unreach += 1

        if src_ip:
            self.src_counter[src_ip] += 1

        if dst_port:
            self.dst_port_counter[dst_port] += 1

        # directional ip-pair aggregation
        if src_ip and dst_ip:
            self._bump(
                self._ip_pairs,
                (src_ip, dst_ip),
                length,
                l4,
                flags,
                icmp_info,
                ts or 0.0,
            )

        # flow (5-tuple) aggregation
        proto = l4 or "OTHER"
        sp = int(src_port) if (src_port is not None) else 0
        dp = int(dst_port) if (dst_port is not None) else 0
        if src_ip and dst_ip:
            self._bump(
                self._flows,
                (src_ip, sp, dst_ip, dp, proto),
                length,
                l4,
                flags,
                icmp_info,
                ts or 0.0,
            )

    def get_derived_features(self) -> Dict:
        def _safe_div(n: float | int, d: float | int):
            return (n / d) if d else None

        num_flows = len(self._flows)
        num_ip_pairs = len(self._ip_pairs)

        all_src_ips = {flow_key[0] for flow_key in self._flows.keys()}
        all_dst_ips = {flow_key[2] for flow_key in self._flows.keys()}

        total_pkts_in_flows = sum(c["pkts"] for c in self._flows.values())
        total_bytes_in_flows = sum(c["bytes"] for c in self._flows.values())
        total_syn_in_flows = sum(c["syn"] for c in self._flows.values())
        total_ack_in_flows = sum(c["ack"] for c in self._flows.values())

        flow_durations: List[float] = []
        for c in self._flows.values():
            first_ts = c.get("first_ts")
            last_ts = c.get("last_ts")
            if isinstance(first_ts, (int, float)) and isinstance(last_ts, (int, float)):
                dur = max(0.0, last_ts - first_ts)
                flow_durations.append(dur)
        avg_flow_duration = _safe_div(sum(flow_durations), len(flow_durations))

        return {
            "avg_pkt_size": _safe_div(self.bytes, self.pkts),
            "tcp_ratio": _safe_div(self.tcp, self.pkts),
            "udp_ratio": _safe_div(self.udp, self.pkts),
            "icmp_ratio": _safe_div(self.icmp, self.pkts),
            "fin_pkts": self.fin,
            "rst_pkts": self.rst,
            "syn_fin_ratio": _safe_div(self.syn, self.fin),
            "icmp_echo_req": self.icmp_echo_req,
            "icmp_unreach": self.icmp_unreach,
            "active_flows": num_flows,
            "active_src_ips": len(all_src_ips),
            "active_dst_ips": len(all_dst_ips),
            "avg_pkts_per_flow": _safe_div(total_pkts_in_flows, num_flows),
            "avg_bytes_per_flow": _safe_div(total_bytes_in_flows, num_flows),
            "avg_flow_duration": avg_flow_duration,
            "syn_per_flow": _safe_div(total_syn_in_flows, num_flows),
            "ack_per_flow": _safe_div(total_ack_in_flows, num_flows),
            "distinct_ip_pairs": num_ip_pairs,
            "unique_dst_ports": len(self.dst_port_counter),
        }

    def to_timeseries_record(self, interval: int, t_start: float, t_end: float) -> Dict:
        dt = max(0.0, (t_end - t_start))
        pps = (float(self.pkts) / dt) if dt > 0 else None
        bps = ((float(self.bytes) * 8.0) / dt) if dt > 0 else None
        features = self.get_derived_features()
        record = {
            "interval": int(interval),
            "t_start": float(t_start),
            "t_end": float(t_end),
            "pkts": int(self.pkts),
            "bytes": int(self.bytes),
            "pps": pps,
            "bps": bps,
            "avg_pkt_size": features["avg_pkt_size"],
            "tcp_pkts": int(self.tcp),
            "udp_pkts": int(self.udp),
            "icmp_pkts": int(self.icmp),
            "other_l4_pkts": int(self.other_l4),
            "tcp_ratio": features["tcp_ratio"],
            "udp_ratio": features["udp_ratio"],
            "icmp_ratio": features["icmp_ratio"],
            "syn_pkts": int(self.syn),
            "ack_pkts": int(self.ack),
            "fin_pkts": self.fin,
            "rst_pkts": self.rst,
            "syn_fin_ratio": features["syn_fin_ratio"],
            "icmp_echo_req": self.icmp_echo_req,
            "icmp_unreach": self.icmp_unreach,
            "active_flows": features["active_flows"],
            "active_src_ips": features["active_src_ips"],
            "active_dst_ips": features["active_dst_ips"],
            "unique_dst_ports": features["unique_dst_ports"],
            "avg_pkts_per_flow": features["avg_pkts_per_flow"],
            "avg_bytes_per_flow": features["avg_bytes_per_flow"],
            "avg_flow_duration": features["avg_flow_duration"],
            "syn_per_flow": features["syn_per_flow"],
            "ack_per_flow": features["ack_per_flow"],
            "distinct_ip_pairs": features["distinct_ip_pairs"],
        }
        return record
