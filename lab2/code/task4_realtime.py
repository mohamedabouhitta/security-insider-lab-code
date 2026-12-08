"""Task 4: use the trained models in real time.

replay       stream the held-out test flows one by one, in time order, through both models
live         read packets (pcap file or '-' for stdin, e.g. from tcpdump -U -w -), build flows
             with flowmeter.py and classify every flow the moment it ends
live-report  match a live run against the phases written by traffic.py
"""
import argparse
import csv
import json
import sys
import time
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from common import DARK, IMAGES, MODELS, ORANGE, RESULTS, TEAL, clean, load_raw, split
from flowmeter import FlowMeter, read_pcap

BUNDLES = {"Decision Tree": "decision_tree.joblib", "Logistic Regression": "logistic_regression.joblib"}
ATTACK_SECONDS = 20 * 60


def load_models():
    return {name: joblib.load(MODELS / file) for name, file in BUNDLES.items()}


def replay(window, threshold):
    df, _ = clean(load_raw())
    _, X_test, _, y_test = split(df)
    order = X_test.sort_index().index
    X_stream, y_stream = X_test.loc[order], y_test.loc[order].to_numpy()
    models = load_models()
    out = {"flows": len(order), "window": window, "threshold": threshold, "models": {}}
    predicted = {}

    true_alarm = pd.Series(y_stream).rolling(window, min_periods=1).mean().to_numpy() >= threshold
    for name, bundle in models.items():
        model, features = bundle["model"], bundle["features"]
        rows = X_stream[features]
        preds = np.empty(len(rows), dtype=int)
        latency = np.empty(len(rows))
        for i in range(len(rows)):
            row = rows.iloc[[i]]
            start = time.perf_counter()
            preds[i] = model.predict(row)[0]
            latency[i] = time.perf_counter() - start
        alarm = pd.Series(preds).rolling(window, min_periods=1).mean().to_numpy() >= threshold
        first_attack = int(np.argmax(y_stream == 1))
        first_alarm = int(np.argmax(alarm))
        predicted[name] = preds
        out["models"][name] = {
            "flow_accuracy": round(float((preds == y_stream).mean()), 5),
            "latency_us_median": round(float(np.median(latency) * 1e6), 1),
            "latency_us_p99": round(float(np.percentile(latency, 99) * 1e6), 1),
            "flows_per_second": round(float(1 / latency.mean())),
            "first_attack_flow": first_attack,
            "first_alarm_flow": first_alarm,
            "attack_flows_before_alarm": int(y_stream[:first_alarm].sum()),
            "alarm_agrees_with_truth": round(float((alarm == true_alarm).mean()), 5),
            "alarm_before_any_attack": bool(alarm[:first_attack].any()),
        }
    out["attack_flows_per_second_in_dataset"] = round(128027 / ATTACK_SECONDS, 1)

    bins = 150
    pos = np.asarray(order, dtype=float) / 1000
    edges = np.linspace(0, len(order), bins + 1).astype(int)
    centers = [pos[a:b].mean() for a, b in zip(edges[:-1], edges[1:])]
    share = lambda v: [v[a:b].mean() * 100 for a, b in zip(edges[:-1], edges[1:])]
    fig, ax = plt.subplots(figsize=(6.4, 2.2))
    ax.fill_between(centers, share(y_stream), color=ORANGE, alpha=0.35, linewidth=0, label="true DDoS share")
    ax.plot(centers, share(predicted["Decision Tree"]), color=TEAL, linewidth=1.4, label="Decision Tree")
    ax.plot(centers, share(predicted["Logistic Regression"]), color=DARK, linewidth=1, linestyle=(0, (3, 2)),
            label="Logistic Regression")
    ax.set_ylabel("Flows classified DDoS (%)")
    ax.set_xlabel("Position in the file (thousand flows, in time order)")
    ax.set_ylim(0, 100)
    ax.set_xlim(0, pos.max())
    ax.legend(frameon=False, ncol=3, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, 1.2))
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout()
    fig.savefig(IMAGES / "lab2_realtime_replay.png", dpi=300)
    plt.close(fig)

    out["timeline"] = {
        "position_k": [round(c, 2) for c in centers],
        "true": [round(s, 1) for s in share(y_stream)],
        **{name: [round(s, 1) for s in share(p)] for name, p in predicted.items()},
    }
    (RESULTS / "task4_realtime_replay.json").write_text(json.dumps(out, indent=2))
    print(json.dumps({k: v for k, v in out.items() if k != "timeline"}, indent=2))


def live(source, idle_timeout, out_csv, emulate_padding, summary):
    models = load_models()
    tick = {"second": None, "flows": 0, "tree": 0, "logreg": 0}

    def print_tick():
        if tick["second"] is not None:
            print(f"{time.strftime('%H:%M:%S', time.localtime(tick['second']))}  flows {tick['flows']:4d}   "
                  f"tree says DDoS {tick['tree']:4d}   logreg says DDoS {tick['logreg']:4d}", flush=True)
    meter = FlowMeter(idle_timeout=idle_timeout, emulate_padding=emulate_padding)
    stream = sys.stdin.buffer if source == "-" else open(source, "rb")
    model_features = list(dict.fromkeys(f for bundle in models.values() for f in bundle["features"]))
    fields = ["start", "end", "src", "dst", "fwd_packets", "bwd_packets", "fwd_max", "fwd_total",
              "min_seg_fwd", "dt", "lr", "classify_ms"] + model_features
    writer = None
    if out_csv:
        handle = open(out_csv, "w", newline="")
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()

    def classify(flow):
        feats = flow.features()
        start = time.perf_counter()
        verdict = {}
        for name, bundle in models.items():
            row = pd.DataFrame([{f: feats[f] for f in bundle["features"]}])
            verdict[name] = "DDoS" if bundle["model"].predict(row)[0] == 1 else "BENIGN"
        ms = (time.perf_counter() - start) * 1000
        rec = {
            "start": f"{flow.start:.6f}", "end": f"{flow.last:.6f}",
            "src": f"{flow.src[0]}:{flow.src[1]}", "dst": f"{flow.dst[0]}:{flow.dst[1]}",
            "fwd_packets": feats["Total Fwd Packets"], "bwd_packets": feats["Total Backward Packets"],
            "fwd_max": int(feats["Fwd Packet Length Max"]), "fwd_total": int(feats["Total Length of Fwd Packets"]),
            "min_seg_fwd": feats["min_seg_size_forward"],
            "dt": verdict["Decision Tree"], "lr": verdict["Logistic Regression"], "classify_ms": f"{ms:.2f}",
            **{f: feats[f] for f in model_features},
        }
        if summary:
            second = int(flow.last)
            if second != tick["second"]:
                print_tick()
                tick.update(second=second, flows=0, tree=0, logreg=0)
            tick["flows"] += 1
            tick["tree"] += rec["dt"] == "DDoS"
            tick["logreg"] += rec["lr"] == "DDoS"
        else:
            print(f"{time.strftime('%H:%M:%S', time.localtime(flow.last))}  {rec['src']:>21} -> {rec['dst']:<21} "
                  f"pkts {rec['fwd_packets']}/{rec['bwd_packets']:<3} fwd max {rec['fwd_max']:>4}  "
                  f"tree: {rec['dt']:<6}  logreg: {rec['lr']:<6} ({ms:.1f} ms)", flush=True)
        if writer:
            writer.writerow(rec)
            handle.flush()

    for ts, buf, datalink in read_pcap(stream):
        for flow in meter.packet(ts, buf, datalink):
            classify(flow)
    for flow in meter.flush():
        classify(flow)
    if summary:
        print_tick()


def logreg_contributions(flows, top=4):
    """Average weight * scaled value per feature over the given flows (what pushed Logistic Regression)."""
    bundle = joblib.load(MODELS / BUNDLES["Logistic Regression"])
    pipe, features = bundle["model"], bundle["features"]
    if flows.empty or not set(features) <= set(flows.columns):
        return {}
    scaled = pipe.named_steps["minmaxscaler"].transform(flows[features])
    contrib = pd.Series((scaled * pipe.named_steps["logisticregression"].coef_[0]).mean(axis=0), index=features)
    return contrib.sort_values(ascending=False).head(top).round(2).to_dict()


def live_report(flows_csv, phases_json, out_json, server_port):
    flows = pd.read_csv(flows_csv)
    phases = json.loads(Path(phases_json).read_text())
    to_server = flows["dst"].str.endswith(f":{server_port}")
    flows["client"] = np.where(to_server, flows["src"], flows["dst"])

    def shares(sel):
        if not len(sel):
            return {"flows": 0}
        return {
            "flows": len(sel),
            "tree_ddos": round(float((sel["dt"] == "DDoS").mean()), 4),
            "logreg_ddos": round(float((sel["lr"] == "DDoS").mean()), 4),
            "fwd_max": sel["fwd_max"].value_counts().head(3).to_dict(),
            "fwd_total": sel["fwd_total"].value_counts().head(3).to_dict(),
            "min_seg_fwd": sel["min_seg_fwd"].value_counts().to_dict(),
        }

    rows = {}
    for phase in phases:
        in_phase = (flows["start"] >= phase["start"]) & (flows["start"] <= phase["end"] + 1)
        per_connection = flows[in_phase].groupby("client").agg(
            tree=("dt", lambda v: (v == "DDoS").any()), logreg=("lr", lambda v: (v == "DDoS").any()))
        flagged_by_lr = flows[in_phase & to_server & (flows["lr"] == "DDoS")]
        rows[phase["name"]] = {
            "description": phase["description"],
            "connections": phase["connections"],
            "seconds": round(phase["end"] - phase["start"], 1),
            "connections_seen": len(per_connection),
            "connections_flagged_tree": round(float(per_connection["tree"].mean()), 4),
            "connections_flagged_logreg": round(float(per_connection["logreg"].mean()), 4),
            "all_flows": shares(flows[in_phase]),
            "flows_to_server": shares(flows[in_phase & to_server]),
            "flows_from_server": shares(flows[in_phase & ~to_server]),
            "logreg_top_contributions_flagged": logreg_contributions(flagged_by_lr),
        }
    rows["classify_ms_median"] = float(flows["classify_ms"].median())
    rows["classify_ms_p99"] = float(flows["classify_ms"].quantile(0.99))
    Path(out_json).write_text(json.dumps(rows, indent=2))
    print(json.dumps(rows, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("replay")
    p.add_argument("--window", type=int, default=200)
    p.add_argument("--threshold", type=float, default=0.5)
    p = sub.add_parser("live")
    p.add_argument("--pcap", default="-", help="pcap file, or - for stdin")
    p.add_argument("--idle-timeout", type=float, default=10.0)
    p.add_argument("--out", help="write one CSV row per classified flow")
    p.add_argument("--no-padding", action="store_true", help="do not emulate Ethernet padding")
    p.add_argument("--summary", action="store_true", help="print one line per second instead of one per flow")
    p = sub.add_parser("live-report")
    p.add_argument("flows_csv")
    p.add_argument("phases_json")
    p.add_argument("--out", default=str(RESULTS / "task4_live.json"))
    p.add_argument("--server-port", type=int, default=8080)
    args = parser.parse_args()

    if args.cmd == "replay":
        replay(args.window, args.threshold)
    elif args.cmd == "live":
        live(args.pcap, args.idle_timeout, args.out, not args.no_padding, args.summary)
    else:
        live_report(args.flows_csv, args.phases_json, args.out, args.server_port)


if __name__ == "__main__":
    main()
