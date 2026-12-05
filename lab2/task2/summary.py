# Task 2: summarise the CIC-IDS-2017 CSV files (plain Python, no extra packages)
import csv, collections, glob, os

folder = "data/MachineLearningCVE"
print(f"{'file':58s}{'size MB':>8s}{'rows':>9s}  labels")
for path in sorted(glob.glob(folder + "/*.csv")):
    with open(path, encoding="utf-8", errors="replace") as f:
        rows = csv.reader(f)
        header = next(rows)
        labels = collections.Counter(r[-1].strip() for r in rows)
    mb = os.path.getsize(path) / 1e6
    text = ", ".join(f"{k} {v}" for k, v in labels.most_common())
    print(f"{os.path.basename(path):58s}{mb:8.0f}{sum(labels.values()):9d}  {text}")

# the DDoS file in detail (the file named in the task)
path = folder + "/Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv"
with open(path, encoding="utf-8", errors="replace") as f:
    rows = csv.reader(f)
    header = next(rows)
    inf = nan = dup = 0
    seen = set()
    for r in rows:
        inf += sum(v in ("Infinity", "-Infinity") for v in r[:-1])
        nan += sum(v in ("NaN", "") for v in r[:-1])
        t = tuple(r)
        dup += t in seen
        seen.add(t)
print()
print("DDoS file:", len(header), "columns (78 features + Label)")
print("first column name:", repr(header[0]), " last:", repr(header[-1]))
print("cells with Infinity:", inf, " cells with NaN/empty:", nan, " duplicate rows:", dup)
