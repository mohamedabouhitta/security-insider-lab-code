"""Lab 4, Task 2: the real-time cycle  capture -> flowmeter -> classifier -> XDP filter.

Every cycle: capture packets on veth-srv for a few seconds, turn the capture into flows with
CICFlowMeter, classify every flow with the saved Gradient Boosting model, and block the source
address of a flow that is classified as an attack with xdp-filter.
"""
import argparse
import itertools
import json
import subprocess
import time
from pathlib import Path

from classify import classify, load_model

CFM_BIN = Path("/opt/cfm/build/install/CICFlowMeter/bin")
IFACE = "veth-srv"


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kw)


def capture(pcap, seconds, iface=IFACE):
    """Stage 1: packets that reach the interface (packets dropped by XDP are not seen here)."""
    subprocess.run(["tcpdump", "-i", iface, "-n", "-Z", "root", "-G", str(seconds), "-W", "1", "-w", str(pcap)],
                   check=True, capture_output=True)


def flowmeter(pcap, outdir):
    """Stage 2: packets -> flows (CICFlowMeter writes <pcap name>_Flow.csv)."""
    run(["./cfm", str(pcap), str(outdir)], cwd=CFM_BIN)
    return Path(outdir) / (Path(pcap).name + "_Flow.csv")


def block(ip):
    """Stage 4: drop everything from this source address, in the kernel."""
    run(["xdp-filter", "ip", "-m", "src", ip])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--window", type=int, default=10, help="seconds of traffic per cycle")
    ap.add_argument("--cycles", type=int, default=3, help="number of cycles, 0 = run until stopped")
    ap.add_argument("--threshold", type=float, default=0.5)
    ap.add_argument("--show", type=int, default=5, help="flows printed per cycle (all go to the log)")
    ap.add_argument("--work", default="/tmp/rt")
    ap.add_argument("--log", default="/work/results/flows.jsonl")
    a = ap.parse_args()

    work = Path(a.work)
    (work / "pcap").mkdir(parents=True, exist_ok=True)
    (work / "flows").mkdir(parents=True, exist_ok=True)
    Path(a.log).parent.mkdir(parents=True, exist_ok=True)
    bundle = load_model()
    blocked = set()

    for cycle in (range(1, a.cycles + 1) if a.cycles else itertools.count(1)):
        t0 = time.time()
        pcap = work / "pcap" / f"cycle{cycle}.pcap"
        capture(pcap, a.window)
        csv = flowmeter(pcap, work / "flows")
        flows = classify(csv, bundle, a.threshold)
        npk = len(run(["tcpdump", "-nr", str(pcap)]).stdout.splitlines()) if pcap.exists() else 0
        n_att = int((flows.verdict == "attack").sum())
        print(f"\n=== cycle {cycle}" + (f"  (filter test: threshold {a.threshold}, every flow counts as attack)" if a.threshold < 0.5 else ""))
        print(f"1 capture     {a.window} s on {IFACE}: {npk} packets")
        print(f"2 flowmeter   {len(flows)} flows")
        print(f"3 classifier  {len(flows) - n_att} normal, {n_att} attack")
        todo = []
        with open(a.log, "a") as log:
            for f in flows.itertuples():
                action = "-"
                if f.verdict == "attack" and f.src not in blocked:
                    block(f.src)
                    blocked.add(f.src)
                    action = f"blocked {f.src}"
                    todo.append(f.src)
                log.write(json.dumps({"time": time.strftime("%H:%M:%S"), "cycle": cycle, "src": f.src, "sport": int(f.sport),
                                      "dst": f.dst, "dport": int(f.dport), "proto": int(f.proto),
                                      "p_attack": float(f.p_attack), "verdict": f.verdict, "action": action}) + "\n")
        print("4 xdp-filter  " + (("blocked " + ", ".join(todo)) if todo else "nothing to block"))
        for f in flows.head(a.show).itertuples():
            print(f"    {f.src}:{f.sport} -> {f.dst}:{f.dport}  p(attack)={f.p_attack:.3f}  {f.verdict}")
        if len(flows) > a.show:
            print(f"    ... {len(flows) - a.show} more flows in the log")
        print(f"cycle {cycle} took {time.time() - t0:.1f} s")


if __name__ == "__main__":
    main()
