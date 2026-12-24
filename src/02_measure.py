"""Measure each large mailed campaign against households that were not mailed."""
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.neighbors import NearestNeighbors
from sklearn.model_selection import cross_val_predict
from common import *

B = 1000

def rf_overlap(X, t, change):
    p = cross_val_predict(RandomForestClassifier(n_estimators=500, min_samples_leaf=20, random_state=1),
                          X, t, cv=5, method="predict_proba")[:, 1]
    w = overlap_weights(np.clip(p, .02, .98), t)
    return gap(change, t, w)

def matched(X, t, change):
    """1:1 nearest neighbour on the propensity logit with replacement, caliper 0.2 SD."""
    p = np.clip(propensity(X, t), 1e-6, 1 - 1e-6); l = np.log(p / (1 - p))
    c = np.where(t == 0)[0]; tr = np.where(t == 1)[0]
    d, j = NearestNeighbors(n_neighbors=1).fit(l[c, None]).kneighbors(l[tr, None])
    ok = d[:, 0] <= 0.2 * l.std()
    return np.mean(change[tr[ok]] - change[c[j[ok, 0]]]), int(ok.sum()), len(np.unique(c[j[ok, 0]]))

def main():
    hw, camp, desc = tables()
    rows, balance = [], []
    for cid, label in CAMPAIGNS.items():
        X, t, pre, post = frame(hw, camp, desc, cid)
        change = post - pre
        naive = post[t == 1].mean() - post[t == 0].mean()
        did = change[t == 1].mean() - change[t == 0].mean()
        est, w, lo, hi, se = did_overlap(X, t, change, B=B)
        match_est, n_matched, n_unique = matched(X, t, change)
        Xp, tp, prep, postp = frame(hw, camp, desc, cid, placebo=True)
        pl, _, pllo, plhi, _ = did_overlap(Xp, tp, postp - prep, B=B)
        X1, t1, pre1, post1 = frame(hw, camp, desc, cid, only_this=True)
        only, _ = did_overlap(X1, t1, post1 - pre1)
        cap = np.quantile(np.r_[pre, post], .99)
        winsor, _ = did_overlap(X, t, np.minimum(post, cap) - np.minimum(pre, cap))
        base = wmean(post[t == 1], w[t == 1]) - est      # expected spend had they not been mailed
        ess = lambda v: v.sum() ** 2 / (v ** 2).sum()
        smds = {f: (smd(X[f].values, t, np.ones(len(t))), smd(X[f].values, t, w)) for f in FEATURES}
        balance += [{"campaign": cid, "feature": f, "smd_before": a, "smd_after": b} for f, (a, b) in smds.items()]
        start, end = windows(desc, cid)
        rows.append({"campaign": cid, "label": label, "weeks": end - start + 1,
                     "mailed": int(t.sum()), "control": int((t == 0).sum()),
                     "effective_mailed": ess(w[t == 1]), "effective_control": ess(w[t == 0]),
                     "naive_gap": naive, "did_unweighted": did,
                     "did_overlap": est, "ci_low": lo, "ci_high": hi, "lift_pct": 100 * est / base,
                     "counterfactual_weekly_spend": base,
                     "placebo": pl, "placebo_low": pllo, "placebo_high": plhi,
                     "did_random_forest_weights": rf_overlap(X, t, change),
                     "did_matched": match_est, "matched_mailed": n_matched, "distinct_controls_used": n_unique,
                     "did_only_this_campaign": only, "mailed_only_this": int(t1.sum()),
                     "did_capped_99th": winsor,
                     "max_abs_smd_before": max(abs(a) for a, _ in smds.values()),
                     "max_abs_smd_after": max(abs(b) for _, b in smds.values()),
                     "min_detectable_effect": 2.8 * se})
    res = pd.DataFrame(rows)
    res.to_csv(OUT / "campaign_results.csv", index=False)
    pd.DataFrame(balance).to_csv(OUT / "balance.csv", index=False)
    print(res.T.to_string())

if __name__ == "__main__":
    main()
