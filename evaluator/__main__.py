#!/usr/bin/env python3

import argparse
from . import run


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Evaluator: listens on ZMQ and evaluates received records/windows with ML models.",
    )
    ap.add_argument(
        "--endpoint",
        required=True,
        help='ZeroMQ endpoint, e.g. "tcp://127.0.0.1:7777".',
    )
    ap.add_argument(
        "--model-type",
        choices=["rf", "lr", "xgb", "lstm"],
        required=True,
        help="Which model to run.",
    )
    ap.add_argument(
        "--models-dir",
        default="ml/models",
        help="Directory containing saved model and meta files.",
    )
    ap.add_argument(
        "--log-path",
        required=True,
        help="CSV file to append predictions to.",
    )
    args = ap.parse_args()

    run(
        endpoint=args.endpoint,
        model_type=args.model_type,
        models_dir=args.models_dir,
        log_path=args.log_path,
    )


if __name__ == "__main__":
    main()
