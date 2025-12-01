#!/usr/bin/env python3

import signal
import sys
import time
from pathlib import Path
from typing import Optional

import pcapy

from .metrics import RollingMetrics, TS_FIELDNAMES
from .export import CSVTimeSeriesExporter
from .parser import parse_packet
from .realtime_pub import ZMQTimeSeriesPublisher


def run(
    interface: str,
    bpf: Optional[str],
    report_every: float,
    *,
    ts_dir: Optional[str] = None,
    ts_prefix: str = "preprocessor",
    pub_endpoint: Optional[str] = None,
    pub_window: int = 60,
    pub_policy: str = "window",
) -> None:
    if not interface:
        print("No interface specified. Please pass -i/--interface.", file=sys.stderr)
        sys.exit(1)

    cap = pcapy.open_live(interface, 65535, True, 50)
    if bpf:
        cap.setfilter(bpf)

    cap.setnonblock(1)

    print(f"[i] capturing on {interface} with BPF: {bpf or '(none)'}")

    metrics = RollingMetrics()
    last_report = time.time()
    window_start = last_report
    interval = 0
    ts_exporter = (
        CSVTimeSeriesExporter(Path(ts_dir), ts_prefix, TS_FIELDNAMES)
        if ts_dir
        else None
    )
    stop = False

    def handle_sigint(signum, frame):
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, handle_sigint)

    def on_packet(hdr, data: bytes) -> None:
        length = hdr.getlen()
        try:
            sec, usec = hdr.getts()
            ts = float(sec) + (float(usec) / 1e6)
        except Exception:
            ts = time.time()
        l4, flags, src, dst, sport, dport, icmp_info = parse_packet(data)
        metrics.add(length, l4, flags, src, dst, sport, dport, icmp_info, ts=ts)

    publisher = None
    if pub_endpoint:
        try:
            publisher = ZMQTimeSeriesPublisher(
                pub_endpoint, window=pub_window, send_policy=pub_policy
            )
            print(
                f"[pub] ZeroMQ publishing enabled on {pub_endpoint} (policy={pub_policy}, window={pub_window})"
            )
        except Exception as e:
            print(
                f"[pub] failed to init publisher: {e}. Continuing without PUB/SUB.",
                file=sys.stderr,
            )
            publisher = None

    while not stop:
        cap.dispatch(0, on_packet)
        now = time.time()
        if now - last_report >= report_every:
            print(f"[{time.strftime('%H:%M:%S')}]")

            record = metrics.to_timeseries_record(
                interval=interval, t_start=window_start, t_end=now
            )
            if ts_exporter:
                ts_exporter.write(record)
            if publisher:
                publisher.publish(record)

            interval += 1
            window_start = now
            metrics.reset()
            last_report = now

    if ts_exporter:
        ts_exporter.close()
    if publisher:
        publisher.close()

    print("\n[preprocessor] bye")
