#!/bin/sh
# Lab 2, Task 1: turn a capture file into flows with CICFlowMeter (Linux build in Docker).
# Usage: sh run.sh /path/to/capture.pcapng        (needs editcap, part of Wireshark)
set -e
CAPTURE="${1:?path to a .pcap or .pcapng capture}"
CAPTURE="$(cd "$(dirname "$CAPTURE")" && pwd)/$(basename "$CAPTURE")"
cd "$(dirname "$0")"
mkdir -p input output
# the tool reads pcap, not pcapng
editcap -F pcap "$CAPTURE" input/my_capture.pcap
docker build -t cfm .
docker run --rm -v "$PWD/input:/in:ro" -v "$PWD/output:/out" cfm \
  sh -c 'cd build/install/CICFlowMeter/bin && ./cfm /in/my_capture.pcap /out'
