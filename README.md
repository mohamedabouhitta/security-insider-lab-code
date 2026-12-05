# Security Insider Lab I: lab code

Code of Labs 1 to 4, University of Passau. Group: Mohamed Abouhitta, Mahmoud Salama.
Lab 5 code follows with the Lab 5 report.

| Folder | Content |
|---|---|
| [`lab1/`](lab1/README.md) | network monitoring: the commands we used (this lab has no program code) |
| [`lab2/`](lab2/README.md) | CICFlowMeter, CIC-IDS-2017 dataset, preprocessing, training, real-time use |
| [`lab3/`](lab3/README.md) | classifiers and neural networks, eBPF/XDP filter, xdp-tools |
| [`lab4/`](lab4/README.md) | xdp-tools setup, real-time cycle, web interface, containers |

## Try it first (a few minutes)

Start Docker, then:

```bash
git clone https://github.com/mohamedabouhitta/security-insider-lab-code.git
cd security-insider-lab-code

# Nginx, Apache and a client that pings both (Lab 4, Task 4)
./lab4/task4/check.sh

# XDP packet filtering with xdp-filter and xdpdump (Lab 4, Task 1); the first build takes a few minutes
docker build -t xdp-lab4 lab4/task1
docker run --rm --privileged -v "$PWD/lab4/task1":/work xdp-lab4 bash /work/run_examples.sh
```

In the first, both pings show `0% packet loss` and both web pages answer. In the second, the blocked sender gets
`0 received` while the other one gets all 5 packets. Neither needs the dataset.

## All parts at a glance

| What | Needs the dataset | x86 only | Time on our Intel Mac (without image builds) |
|---|---|---|---|
| Lab 2, Task 1: CICFlowMeter | no (any capture file) | yes | about 2 minutes including the build |
| Lab 2, Task 2: dataset overview | yes | no | about 1 minute |
| Lab 2, Tasks 2 to 4: training and replay | yes | no | about 10 minutes |
| Lab 3, Tasks 1 to 3: classifiers and neural networks | yes | no | about 30 minutes, mostly the SVM |
| Lab 3, Tasks 4 and 5: XDP | no | no | under 1 minute |
| Lab 4, Tasks 1 and 4 | no | no | under 1 minute each |
| Lab 4, Tasks 2 and 3 | no (trained model included) | yes | under 1 minute each |

## What you need

- Docker Desktop (or Docker Engine with the Compose plugin) and git. The images download their tools while they are built, so an internet connection is needed.
- Wireshark (`editcap`) for Lab 2, Task 1.
- An Intel/x86 machine for Lab 2 Task 1 and Lab 4 Tasks 2 and 3: the native library of CICFlowMeter (jnetpcap) exists only for x86.
- About 10 GB of free disk space for all images, and 4 GB of memory for Docker.
- The commands are for a macOS or Linux shell. We did not test Windows; WSL 2 would be the natural choice there.
- XDP needs a Linux kernel. On macOS the containers use the Linux VM of Docker Desktop and run with `--privileged`.

## Dataset (not in the repository)

Download `MachineLearningCSV.zip` (about 235 MB) from the [CIC-IDS-2017 page](https://www.unb.ca/cic/datasets/ids-2017.html)
and unpack it in the top folder of this repository, so that this file exists:

```
data/MachineLearningCVE/Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv
```

All commands below start in the top folder of the repository. Start with the lab you want; the one dependency
between labs is that Lab 4 Task 2 can retrain its model with the image built in Lab 3 (the trained model is included).

The `.log` files and `results/` folders hold the output of our own runs. Running the scripts again overwrites some of them,
and numbers such as timings depend on the machine. `git checkout .` brings the saved versions back.

## If something fails

| Message or symptom | What to do |
|---|---|
| `failed to connect to the docker API` or `Cannot connect to the Docker daemon` | start Docker and wait until it is running |
| `read-only file system` or `unexpected EOF` from Docker | usually the disk is full: free space and restart Docker |
| `port is already allocated` (Lab 4, Task 3) | use `-p 8081:8080` and open http://localhost:8081 |
| `exec format error`, or the flowmeter fails to load | the part is x86 only, see the table above |
| a file `Friday-WorkingHours-...csv` is not found | check the path in the dataset section |
