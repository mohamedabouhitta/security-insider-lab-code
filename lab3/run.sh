#!/bin/sh
# Lab 3 tasks 1-3 in Docker. Usage: sh run.sh /path/to/Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv
set -e
cd "$(dirname "$0")"
CSV="${1:?path to the DDoS csv file}"
docker build -t lab3 code
for step in task1_classifiers task2_neural task3_compare; do
  docker run --rm -v "$PWD:/work" -v "$(dirname "$CSV"):/data:ro" -e DDOS_CSV="/data/$(basename "$CSV")" lab3 python $step.py
done
