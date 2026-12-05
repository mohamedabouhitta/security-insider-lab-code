# Lab 3: classifiers, neural networks, eBPF/XDP

All commands start in the top folder of the repository.

## Tasks 1 to 3: training and comparing classifiers

Same cleaning, 80/20 split and 20 features as in Lab 2.

| File in `code/` | Purpose |
|---|---|
| `common.py` | data preparation |
| `task1_classifiers.py` | Gaussian NB, Gradient Boosting, AdaBoost, k-NN, SVM |
| `task2_neural.py` | MLP, LSTM, CNN (PyTorch) |
| `task3_compare.py` | comparison table and ROC curves |
| `plot_curves.py` | validation-loss figure |

```bash
sh lab3/run.sh "$PWD/data/MachineLearningCVE/Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv"
docker run --rm -v "$PWD/lab3":/work lab3 python plot_curves.py
```

The whole run took about 30 minutes on our Intel Mac; the SVM takes the longest and prints nothing while it trains.
Results go to `results/`, figures to `images/`. At the end a table compares all eight models; the accuracies are between
98.2% (SVM) and 99.95% (k-Nearest Neighbors).

## Tasks 4 and 5: eBPF/XDP

```bash
docker build -t xdp-lab lab3/task5        # Ubuntu 24.04, xdp-tools: clone, configure, make, install
# Task 5: run the tools of xdp-tools
docker run --rm --privileged -v "$PWD/lab3":/lab xdp-lab bash /lab/task5/check_tools.sh
# Task 4: our blocklist filter, native and generic (skb) mode
docker run --rm --privileged -v "$PWD/lab3/task4":/work xdp-lab bash /work/test.sh native
docker run --rm --privileged -v "$PWD/lab3/task4":/work xdp-lab bash /work/test.sh skb
```

What you should see in Task 4: after blocking 10.0.0.2, its 20 pings get `0 received`, the pings from 10.0.0.3 all arrive,
and after unblocking 10.0.0.2 is answered again.

- `task4/xdp_blocklist.c`: XDP filter with a source-address blocklist and counters. `test.sh` compiles it, loads it with
  `xdp-loader` on a veth pair and pings from two addresses. Our output: `run_native.log`, `run_skb.log`.
- `task5/`: build of xdp-tools and `check_tools.sh`. Our output: `build.log`, `check_tools.log`.
- A blocklist key is the source address in network byte order: 10.0.0.2 is `10 0 0 2` for `bpftool map update`.
