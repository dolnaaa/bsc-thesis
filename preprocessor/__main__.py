#!/usr/bin/env python3

import argparse

from .preprocessor import run


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Network processor module for live DDOS ML evaluation or/and Dataset creation."
    )
    ap.add_argument(
        "-i",
        "--interface",
        required=True,
        help="Interface (e.g. veth0). This argument is required.",
    )
    ap.add_argument(
        "-f",
        "--filter",
        default=None,
        help='BPF filter (e.g. "tcp or udp or icmp").',
    )
    ap.add_argument(
        "-r",
        "--report-every",
        type=float,
        default=1.0,
        help="Report interval in seconds.",
    )
    ap.add_argument(
        "--ts-dir",
        default=None,
        help="Directory to write CSV time-series. If omitted, export is disabled.",
    )
    ap.add_argument(
        "--ts-prefix",
        default="preprocessor",
        help="Filename prefix for CSVs (default: preprocessor).",
    )
    ap.add_argument(
        "--pub-endpoint",
        default=None,
        help='ZeroMQ endpoint to publish to, e.g. "tcp://127.0.0.1:7777". If omitted, publishing is disabled.',
    )
    ap.add_argument(
        "--pub-window",
        type=int,
        default=60,
        help="How many recent records to keep and optionally send each tick.",
    )
    ap.add_argument(
        "--pub-policy",
        choices=["single", "window"],
        default="window",
        help='Send just the latest record ("single") or the last M window ("window").',
    )
    args = ap.parse_args()
    run(
        args.interface,
        args.filter,
        args.report_every,
        ts_dir=args.ts_dir,
        ts_prefix=args.ts_prefix,
        pub_endpoint=args.pub_endpoint,
        pub_window=args.pub_window,
        pub_policy=args.pub_policy,
    )


if __name__ == "__main__":
    main()
