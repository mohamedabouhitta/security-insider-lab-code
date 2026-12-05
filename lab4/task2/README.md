# Lab 4, Task 2: real-time cycle

Capture -> flowmeter -> classifier -> XDP filter, on a virtual network in one Docker container
(user-space classifier + XDP filter, the "acceptable case" of the task). Normal traffic only.

| Stage | Tool | File |
|---|---|---|
| 1 capture | `tcpdump` on `veth-srv` (10 s per cycle) | `realtime.py` |
| 2 flowmeter | CICFlowMeter (same source as in Lab 2) | `realtime.py` |
| 3 classifier | Gradient Boosting of Lab 3, saved in `model/gb_model.joblib` | `classify.py` |
| 4 filter | `xdp-filter ip -m src <address>` (Task 1) | `realtime.py` |

```bash
docker build -t xdp-lab4 ../task1       # once: xdp-tools (Task 1)
docker build -t rt-lab .                # once: flowmeter, Python, a few minutes
docker run --rm --privileged -v "$PWD":/work rt-lab bash /work/run_realtime.sh --cycles 3 --window 10
```

`run_realtime.sh` creates the network (server 10.0.0.1; senders 10.0.0.2 and 10.0.0.3), loads `xdp-filter`,
starts a small web server and normal traffic (web requests from .2, pings from .3), and runs `realtime.py`.
The result of every flow goes to `results/flows.jsonl`.

`--cycles 0` runs the cycle until it is stopped (Ctrl-C).

Requirements: Docker Desktop (Linux VM with eBPF) on an Intel/x86 machine, because the native library of the flowmeter (jnetpcap) exists only for x86. The cycle works in blocks of `--window` seconds (default 10), so it is close to real time, not packet by packet.

Filter test (no attack tool): `--threshold 0` makes every flow count as an attack, to show that the
filter stage blocks the sources: `logs/run_filter_test.log`. The normal run is `logs/run_normal.log`, a longer one with 12 cycles is `logs/run_normal_long.log`.

`train_model.py` trains the model again from the CIC-IDS-2017 file (same data, split and 20 features as in Lab 3;
the `lab3` image is built by `lab3/run.sh`, or with `docker build -t lab3 ../../lab3/code`):
`docker run --rm -v "$PWD":/w -v "$PWD/../../data/MachineLearningCVE":/data:ro -e DDOS_CSV=/data/Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv lab3 python /w/train_model.py`
