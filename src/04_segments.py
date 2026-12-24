"""k-means on behaviour before campaign 8, then the same test and placebo inside each segment."""
import numpy as np, pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score, adjusted_rand_score
from sklearn.preprocessing import StandardScaler
from common import *

COLS = ["weekly_spend", "weekly_trips", "basket_value", "active_share", "private_share",
        "discount_share", "coupon_per_week", "departments", "recency_weeks"]

def main():
    hw, camp, desc = tables()
    start, end = windows(desc, PRIMARY)
    X = features(hw, max(0, start - PRE_WEEKS), start - 1)
    Z = X[COLS].copy()
    for c in ["weekly_spend", "weekly_trips", "basket_value", "coupon_per_week", "recency_weeks"]:
        Z[c] = np.log1p(Z[c].clip(lower=0))            # long right tails
    Z = StandardScaler().fit_transform(Z)
    choice = []
    for k in range(2, 8):
        a = KMeans(k, n_init=25, random_state=1).fit(Z)
        stab = np.mean([adjusted_rand_score(a.labels_, KMeans(k, n_init=10, random_state=s).fit(Z).labels_)
                        for s in range(2, 7)])
        choice.append({"k": k, "silhouette": silhouette_score(Z, a.labels_), "stability_across_seeds": stab,
                       "smallest_segment": np.bincount(a.labels_).min()})
    choice = pd.DataFrame(choice); choice.to_csv(OUT / "kmeans_choice.csv", index=False)
    k = 4   # enough to be actionable; scores for every k are saved next to this file
    lab = pd.Series(KMeans(k, n_init=25, random_state=1).fit_predict(Z), index=X.index)
    order = X.weekly_spend.groupby(lab).mean().sort_values(ascending=False).index
    lab = lab.map({old: i + 1 for i, old in enumerate(order)})
    prof = X[COLS].groupby(lab).mean(); prof.insert(0, "households", lab.value_counts().sort_index())
    prof.index.name = "segment"; prof.to_csv(OUT / "segment_profiles.csv")

    rows = []
    for seg in sorted(lab.unique()):
        ids = lab.index[lab == seg]
        r = {"segment": seg}
        for placebo in (False, True):
            Xs, t, pre, post = frame(hw, camp, desc, PRIMARY, placebo=placebo)
            m = Xs.index.isin(ids)
            key = "placebo" if placebo else "effect"
            r[key + "_mailed"], r[key + "_control"] = int(t[m].sum()), int((t[m] == 0).sum())
            if min(t[m].sum(), (t[m] == 0).sum()) >= 50:
                est, _, lo, hi, _ = did_overlap(Xs[m], t[m], (post - pre)[m], B=1000)
                r.update({key: est, key + "_low": lo, key + "_high": hi})
        rows.append(r)
    res = pd.DataFrame(rows); res.to_csv(OUT / "segment_effects.csv", index=False)
    print(choice, prof.T, res.T, sep="\n\n")

if __name__ == "__main__":
    main()
