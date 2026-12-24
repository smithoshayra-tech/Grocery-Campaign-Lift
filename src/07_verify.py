"""Export analysis frames, run R, and check R and SQL against the Python results."""
import subprocess, numpy as np, pandas as pd
from common import *

def main():
    hw, camp, desc = tables()
    (OUT / "frames").mkdir(exist_ok=True)
    for cid in CAMPAIGNS:
        for kind in ("effect", "placebo"):
            X, t, pre, post = frame(hw, camp, desc, cid, placebo=kind == "placebo")
            X.assign(treated=t, pre=pre, post=post).to_csv(OUT / "frames" / f"campaign_{cid}_{kind}.csv")
    subprocess.run(["Rscript", "r/replicate.R"], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    res = pd.read_csv(OUT / "campaign_results.csv", dtype={"campaign": str}).set_index("campaign")
    r = pd.read_csv(OUT / "r_replication.csv", dtype={"campaign": str})
    checks = []
    for _, row in r.iterrows():
        c = row.campaign
        if row.kind == "effect":
            for col in ("naive", "did_unweighted", "did_overlap"):
                py = res.loc[c, "naive_gap" if col == "naive" else col]
                checks.append(("R", c, col, py, row[col]))
        else:
            checks.append(("R", c, "placebo", res.loc[c, "placebo"], row.did_overlap))
    k = connect().execute("SELECT * FROM campaign_kpis").df()
    k.to_csv(OUT / "campaign_kpis.csv", index=False)
    v = k.set_index(["campaign_id", "grp", "period"]).weekly_spend_per_household
    for c in CAMPAIGNS:
        naive = v[c, "mailed", "campaign"] - v[c, "not mailed", "campaign"]
        did = naive - (v[c, "mailed", "baseline"] - v[c, "not mailed", "baseline"])
        checks.append(("SQL", c, "naive", res.loc[c, "naive_gap"], naive))
        checks.append(("SQL", c, "did_unweighted", res.loc[c, "did_unweighted"], did))
    out = pd.DataFrame(checks, columns=["checked_with", "campaign", "measure", "python", "other"])
    out["difference"] = out.other - out.python
    out.to_csv(OUT / "cross_checks.csv", index=False)
    print(out.to_string(index=False)); print("max abs difference", out.difference.abs().max())
    assert out.difference.abs().max() < 0.01

if __name__ == "__main__":
    main()
