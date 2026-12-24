"""Who will redeem a coupon? Train on campaigns 8 and 13, test on the later campaign 18."""
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from common import *

def dataset(hw, camp, desc, red, cid):
    start, end = windows(desc, cid)
    d = desc[desc.campaign_id == cid].iloc[0]
    X = features(hw, max(0, start - PRE_WEEKS), start - 1)
    X = X[X.index.isin(camp[camp.campaign_id == cid].household_id)].copy()
    past = red[red.redemption_date < d.start_date]
    X["past_redemptions"] = past.groupby("household_id").size().reindex(X.index).fillna(0)
    X["past_campaigns"] = (camp[camp.campaign_id.isin(desc[desc.start_date < d.start_date].campaign_id)]
                           .groupby("household_id").size().reindex(X.index).fillna(0))
    y = X.index.isin(red[red.campaign_id == cid].household_id).astype(int)
    return X, y

def top_share(y, p, share=.2):
    n = int(np.ceil(share * len(y)))
    return y[np.argsort(-p, kind="stable")[:n]].sum() / y.sum()

def main():
    hw, camp, desc = tables()
    red = connect().execute("SELECT * FROM coupon_redemptions").df()
    red["redemption_date"] = pd.to_datetime(red.redemption_date)
    train = [dataset(hw, camp, desc, red, c) for c in ("8", "13")]
    Xtr = pd.concat([a for a, _ in train]); ytr = np.r_[train[0][1], train[1][1]]
    Xte, yte = dataset(hw, camp, desc, red, "18")
    models = {
        "Random forest": RandomForestClassifier(n_estimators=600, min_samples_leaf=10, random_state=1),
        "Logistic regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000)),
    }
    scores = {n: m.fit(Xtr, ytr).predict_proba(Xte)[:, 1] for n, m in models.items()}
    # Rule a marketer could apply today: most past redemptions first, then coupon dollars used.
    scores["Rule: past coupon use"] = (Xte.past_redemptions + Xte.coupon_per_week.rank(pct=True) * .5).values
    rng = np.random.default_rng(1)
    boots = [rng.integers(0, len(yte), len(yte)) for _ in range(2000)]
    rows = []
    for n, p in scores.items():
        auc = [roc_auc_score(yte[i], p[i]) for i in boots]
        diff = [roc_auc_score(yte[i], p[i]) - roc_auc_score(yte[i], scores["Rule: past coupon use"][i]) for i in boots]
        rows.append({"model": n, "test_households": len(yte), "redeemers": int(yte.sum()),
                     "roc_auc": roc_auc_score(yte, p), "auc_low": np.percentile(auc, 2.5),
                     "auc_high": np.percentile(auc, 97.5),
                     "auc_minus_rule_low": np.percentile(diff, 2.5), "auc_minus_rule_high": np.percentile(diff, 97.5),
                     "average_precision": average_precision_score(yte, p),
                     "share_of_redeemers_in_top_20pct": top_share(yte, p),
                     "redeemers_in_top_20pct": int(round(top_share(yte, p) * yte.sum()))})
    res = pd.DataFrame(rows); res.to_csv(OUT / "model_comparison.csv", index=False)
    imp = permutation_importance(models["Random forest"], Xte, yte, scoring="roc_auc", n_repeats=30, random_state=1)
    (pd.DataFrame({"feature": Xte.columns, "auc_drop": imp.importances_mean})
       .sort_values("auc_drop", ascending=False).to_csv(OUT / "feature_importance.csv", index=False))
    pd.DataFrame({"household_id": Xte.index, "redeemed": yte, **scores}).to_csv(OUT / "model_scores_18.csv", index=False)
    print(len(ytr), ytr.sum()); print(res.T)

if __name__ == "__main__":
    main()
