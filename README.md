# Security Insider Lab I: lab code

Code of Labs 1 to 4, University of Passau. Group: Mohamed Abouhitta, Mahmoud Salama.
Lab 5 code follows with the Lab 5 report.

| Folder | Content |
|---|---|
| [`lab1/`](lab1/README.md) | network monitoring: the commands we used (this lab has no program code) |
| [`lab2/`](lab2/README.md) | CICFlowMeter, CIC-IDS-2017 dataset, preprocessing, training, real-time use |
| [`lab3/`](lab3/README.md) | classifiers and neural networks, eBPF/XDP filter, xdp-tools |
| [`lab4/`](lab4/README.md) | xdp-tools setup, real-time cycle, web interface, containers |

## What you need

- Docker Desktop (or Docker Engine with the Compose plugin) and git. The images download their tools while they are built, so an internet connection is needed.
- Wireshark (`editcap`) for Lab 2, Task 1.
- An Intel/x86 machine for Lab 2 Task 1 and Lab 4 Tasks 2 and 3: the native library of CICFlowMeter (jnetpcap) exists only for x86.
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
and numbers such as timings depend on the machine.
