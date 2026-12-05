"""Task 2: summary numbers of the Friday afternoon DDoS file."""
import json

import numpy as np

from common import RESULTS, load_raw


def main():
    df = load_raw()
    labels = df["Label"]
    summary = {
        "rows": len(df),
        "columns": df.shape[1],
        "features": df.shape[1] - 1,
        "labels": labels.value_counts().to_dict(),
        "label_share": labels.value_counts(normalize=True).round(4).to_dict(),
        "top_ports": {
            label: df.loc[labels == label, "Destination Port"].value_counts().head(5).to_dict()
            for label in ("BENIGN", "DDoS")
        },
        "ddos_to_port_80": int(((labels == "DDoS") & (df["Destination Port"] == 80)).sum()),
        "benign_to_port_80": int(((labels == "BENIGN") & (df["Destination Port"] == 80)).sum()),
    }
    typical = ["Total Fwd Packets", "Total Length of Fwd Packets", "Bwd Packet Length Mean", "Flow Duration"]
    summary["medians"] = df.groupby("Label")[typical].median().to_dict("index")
    rows = np.flatnonzero((labels == "DDoS").to_numpy())
    summary["first_ddos_row"], summary["last_ddos_row"] = int(rows.min()), int(rows.max())

    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "task2_dataset.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
