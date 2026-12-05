#!/bin/bash
# Lab 4, Task 2: test network, normal traffic, and the real-time cycle (see README.md).
# Runs inside the rt-lab container (--privileged).
set -e
cd /work

source /work/setup_net.sh

python3 realtime.py "$@"

echo; echo "=== xdp-filter status"
xdp-filter status | head -12
