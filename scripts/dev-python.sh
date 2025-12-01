#!/usr/bin/env bash
set -euo pipefail

IMAGE_NAME="szakdoga-py:3.12"

docker run -it \
  --name thesis \
  --net=host \
  --cap-add=NET_ADMIN \
  --cap-add=NET_RAW \
  --device=nvidia.com/gpu=all \
  -v "$PWD":/workspace \
  -w /workspace \
  -e PYTHONPATH=/workspace \
  "${IMAGE_NAME}" \
  bash
