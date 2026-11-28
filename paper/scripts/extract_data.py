"""Extract the data behind every plot in the paper from the checked-in result tables.

Run from the repository root:  .venv/bin/python paper/scripts/extract_data.py
Every CSV written to paper/data/ is derived only from files under results/.
"""
from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
T = ROOT / "results" / "tables"
OUT = ROOT / "paper" / "data"
OUT.mkdir(parents=True, exist_ok=True)

# 1. Per-class SLA share, final contended study, proposed vs qos_adaptive.
fs = pd.read_csv(T / "final_summary.csv")
cont = fs[fs.study.str.startswith("final_contended")]
order = ["disaster", "medical_emergency", "medical_night", "rural_day",
         "harvest@50Mbps", "school@50Mbps", "disaster@1.5x", "school@1.5x"]
rows = []
for i, cond in enumerate(order):
    r = {"idx": i, "condition": cond}
    for sched, tag in (("proposed", "prop"), ("qos_adaptive", "qos")):
        x = cont[(cont.condition == cond) & (cont.scheduler == sched)].iloc[0]
        for cls in ("healthcare", "agriculture"):
            r[f"{tag}_{cls}"] = round(x[f"{cls}_sla_satisfied_share_mean"], 3)
            r[f"{tag}_{cls}_ci"] = round(x[f"{cls}_sla_satisfied_share_ci95"], 3)
    rows.append(r)
pd.DataFrame(rows).to_csv(OUT / "final_class_sla.csv", index=False)

# 2. Mean over the eight contended conditions, per scheduler.
cols = ["mean_class_sla_mean", "min_class_sla_mean", "healthcare_sla_satisfied_share_mean",
        "education_sla_satisfied_share_mean", "agriculture_sla_satisfied_share_mean",
        "general_sla_satisfied_share_mean", "healthcare_loss_pct_mean", "decisions_applied_mean"]
cont.groupby("scheduler")[cols].mean().round(3).to_csv(OUT / "final_contended_means.csv")

# 3. Primary claims (Mininet) and 5G claims, for the forest plot.
fc = pd.read_csv(T / "final_claims.csv")
fc.to_csv(OUT / "final_claims_copy.csv", index=False)
v = pd.read_csv(T / "v32_claims.csv")
forest = []
for _, r in fc.iterrows():
    if r["metric"] == "core_outage_s":
        continue
    forest.append({"label": r["claim"], "mean": r["mean_diff"], "lo": r["ci_low"], "hi": r["ci_high"]})
for _, r in v.iterrows():
    if r["metric"] == "persistent_ticks":
        continue
    forest.append({"label": r["claim"], "mean": r["mean_diff"], "lo": r["ci_low"], "hi": r["ci_high"]})
f = pd.DataFrame(forest)
f["y"] = range(len(f), 0, -1)
f["ep"] = (f["hi"] - f["mean"]).round(4)
f["em"] = (f["mean"] - f["lo"]).round(4)
f.to_csv(OUT / "forest.csv", index=False)

# 4. Resilience: core-bound (general) outage, full vs no healing.
rs = pd.read_csv(T / "resilience_summary.csv")
res = []
for i, sc in enumerate(["fiber_cut", "repeated_fiber_cut", "backhaul_degradation", "core_switch_failure"]):
    row = {"idx": i, "scenario": sc}
    for var in ("full", "reactive_only", "no_healing"):
        x = rs[(rs.scenario == sc) & (rs.variant == var)].iloc[0]
        row[var] = round(x["general_outage_s_mean"], 3)
        row[var + "_ci"] = round(x["general_outage_s_ci95"], 3)
    res.append(row)
pd.DataFrame(res).to_csv(OUT / "resilience_outage.csv", index=False)

# 5. Synthetic-to-measured transfer curve.
t = json.loads((ROOT / "results" / "slicenet_transfer.json").read_text())
curve = t.get("curve") or t.get("results") or t.get("transfer")
pd.DataFrame(curve).to_csv(OUT / "transfer.csv", index=False)

# 6. 5G arms: pass counts.
cells = pd.read_csv(T / "v32_cells.csv")
cells.groupby("arm")["pass"].sum().to_csv(OUT / "v32_pass_counts.csv")
print("written:", sorted(p.name for p in OUT.iterdir()))
