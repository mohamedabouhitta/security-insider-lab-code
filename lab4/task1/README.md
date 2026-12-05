# Lab 4, Task 1: configuration of eBPF/XDP

The `Dockerfile` in this folder downloads xdp-tools from GitHub and builds it (Ubuntu 24.04, `./configure`, `make`, `make install`, bpftool in the PATH). `run_examples.sh` runs the example commands of xdp-filter and xdpdump on a veth pair (server 10.0.0.1 in the container, senders 10.0.0.2 and 10.0.0.3 in a network namespace).

```bash
docker build -t xdp-lab4 .          # once, a few minutes
docker run --rm --privileged -v "$PWD":/work xdp-lab4 bash /work/run_examples.sh | tee my_run.log     # our output: run_examples.log
# one step at a time, to take a screenshot of each step:
docker run --rm -it --privileged -e PAUSE=1 -v "$PWD":/work xdp-lab4 bash /work/run_examples.sh
```

What you should see: in step 2 the pings from 10.0.0.2 get `0 received` and those from 10.0.0.3 get `5 received`;
in step 3 UDP port 5000 is dropped and port 5001 is answered; in step 5 one packet ends in `DROP` and the others in `PASS`.
With `PAUSE=1`, press Enter before each step.

| Step | Tool | Example |
|---|---|---|
| 1 | xdp-filter | `load`, `status` |
| 2 | xdp-filter | `ip -m src` (block a source address) |
| 3 | xdp-filter | `port -m dst -p udp` (block a UDP port) |
| 4 | xdpdump | `-D` (interfaces and loaded programs) |
| 5 | xdpdump | `--rx-capture entry,exit` (shows the verdict) |
| 6 | xdpdump | `-w file.pcap`, read with `tcpdump -r` |

Step 5 uses fentry/fexit probes and needs kernel BTF (`/sys/kernel/btf/vmlinux`). Without it the script prints the error (Docker Desktop 4.11, kernel 5.10, has none; 4.99, kernel 7.0.14, works).
