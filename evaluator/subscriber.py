#!/usr/bin/env python3

import json
import sys
import os
import csv
from typing import Callable

import zmq

from .models import load_model_adapter


def run(
    *,
    endpoint: str,
    model_type: str,
    models_dir: str = "ml/models",
    log_path: str,
) -> None:
    ctx = zmq.Context.instance()
    sub = ctx.socket(zmq.SUB)
    try:
        sub.connect(endpoint)
        sub.setsockopt(zmq.SUBSCRIBE, b"")
    except Exception as e:
        print(f"[evaluator] failed to connect/subscribe: {e}", file=sys.stderr)
        sys.exit(2)

    try:
        predictor = load_model_adapter(model_type, models_dir)
    except Exception as e:
        print(f"[evaluator] failed to load model: {e}", file=sys.stderr)
        sys.exit(4)
    d = os.path.dirname(log_path)
    if d and not os.path.exists(d):
        os.makedirs(d)
    exists = os.path.exists(log_path)
    log_file = open(log_path, "a", buffering=1, newline="")
    writer = csv.writer(log_file)
    if not exists:
        writer.writerow(["t_end", "score", "pred"])

    print(f"[evaluator] listening on {endpoint}, model_type={model_type}")
    try:
        while True:
            payload = sub.recv()
            msg = json.loads(payload.decode("utf-8"))
            res = predictor(msg)
            if res is None:
                continue
            t_end, score, pred = res
            print(
                f"[pred] model={model_type} t_end={t_end} score={score:.3f} pred={pred}"
            )
            writer.writerow([t_end, score, pred])
    except KeyboardInterrupt:
        print("\n[evaluator] bye")
    finally:
        try:
            sub.close(0)
        except Exception:
            pass
        try:
            log_file.close()
        except Exception:
            pass
