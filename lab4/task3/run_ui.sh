#!/bin/bash
# Lab 4, Task 3: test network, normal traffic, and the web interface (see README.md).
# Runs inside the rt-lab container (--privileged, port 8080 published, lab4 folder mounted at /lab4).
set -e
cd /lab4/task2
source /lab4/task2/setup_net.sh
cd /lab4/task3
python3 ui_server.py
