# Lab 2: machine learning for DDoS detection

All commands start in the top folder of the repository.

## Task 1: CICFlowMeter

Builds CICFlowMeter (commit 98a5eba) in a Linux container and turns a capture file into a table of flows.
Needs `editcap` (Wireshark) and an x86 machine. Use any capture of your own.

```bash
sh lab2/task1/run.sh /path/to/capture.pcapng       # result in lab2/task1/output/
```

`lab2/task1/output/all_84_columns.txt` lists the columns of the result.

## Task 2: the dataset

Overview of all CSV files and details of the DDoS file (plain Python 3, see the dataset section of the top README):

```bash
python3 lab2/task2/summary.py
```

## Tasks 2 to 4: preprocessing, training, real-time use

| File in `code/` | Purpose |
|---|---|
| `common.py` | loading, cleaning, 80/20 split (seed 42), feature ranking |
| `task2_dataset.py` | dataset figures |
| `task3_preprocess.py` | cleaning and selection of 20 features |
| `task4_train.py` | training and evaluation of the models |
| `task4_realtime.py` | real-time use: replay of test flows, or live packets |
| `flowmeter.py` | small flow builder for the live mode |
| `traffic.py`, `live_demo.sh` | local test traffic on 127.0.0.1 and the live demo (macOS) |

```bash
mkdir -p lab2/code/data
cp data/MachineLearningCVE/Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv lab2/code/data/
docker run --rm -v "$PWD/lab2":/lab2 -w /lab2/code python:3.12-slim sh -c \
  "pip install -q -r requirements.txt && python task2_dataset.py && python task3_preprocess.py && python task4_train.py && python task4_realtime.py replay"
```

This takes about 10 minutes. Numbers go to `code/results/`, figures to `images/`, trained models to `code/models/`.

On another machine a rerun can differ slightly from the saved results: in our check, Logistic Regression changed by two
test flows, the Decision Tree search picked another maximum depth with practically the same score, and two features
swapped places in the ranking.

Live demo (optional, the live test of the Lab 2 report). The web server, the normal requests and the flood all stay on
127.0.0.1, the machine itself; do not point the traffic script at anything else. (macOS only, captures on the loopback interface, asks for the sudo password for `tcpdump`; run it after the training above,
which needs to have been done with the same library versions):

```bash
cd lab2/code
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt      # Python 3.12 or newer
./live_demo.sh            # port 8080; ./live_demo.sh 80 for port 80
```

The lines printed while it runs can repeat and jump back about 10 seconds: a new line starts whenever a flow that ended
by idle timeout and a flow that just ended arrive in turn. The summary at the end counts every flow once.
