"""Why the placebo fails: weekly gaps, earlier-campaign exposure, and other outcomes."""
import numpy as np, pandas as pd
from common import *

def weekly_gaps(hw, camp, desc, cid):
    """Weights are fitted on weeks -18..-9 only, then every later week is left free to differ."""
    start, end = windows(desc, cid)
    first = max(0, start - PRE_WEEKS)
    X = features(hw, first, start - 1 - PLACEBO_WEEKS)
    t = groups(camp, desc, cid, X.index)
    X = X.loc[t.index]; t = t.values
    w = overlap_weights(propensity(X, t), t)
    wide = (hw.pivot_table(index="household_id", columns="week_no", values="spend", aggfunc="sum")
              .reindex(X.index).fillna(0))
    return pd.DataFrame([{"campaign": cid, "week": k - start,
                          "period": "used for matching" if k <= start - 1 - PLACEBO_WEEKS
                                    else "before mailing" if k < start else "campaign",
                          "gap": gap(wide[k].values, t, w) if k in wide else np.nan}
                         for k in range(first, end + 1)])

def extra_lift(hw, camp, desc, cid, B=1000):
    """Campaign-period gap minus the gap just before mailing, bootstrapped over households."""
    X, t, pre, during = frame(hw, camp, desc, cid, placebo=True)
    start, end = windows(desc, cid)
    before = weekly_mean(hw, X.index, start - PLACEBO_WEEKS, start - 1).values - pre
    after = weekly_mean(hw, X.index, start, end).values - pre
    est, _, lo, hi, _ = did_overlap(X, t, after - before, B=B)
    return {"campaign": cid, "extra_after_mailing": est, "low": lo, "high": hi}

def outcome_table(hw, camp, desc, cid):
    start, end = windows(desc, cid)
    base = (max(0, start - PRE_WEEKS), start - 1)
    X, t, _, _ = frame(hw, camp, desc, cid)
    w = overlap_weights(propensity(X, t), t)
    out = []
    for name, col in [("weekly trips per household", "trips"), ("basket value", None)]:
        v = {}
        for key, (a, b) in {"pre": base, "post": (start, end)}.items():
            s = hw[(hw.week_no >= a) & (hw.week_no <= b)].groupby("household_id")[["spend", "trips"]].sum()
            s = s.reindex(X.index).fillna(0)
            v[key] = s
        if col:
            change = v["post"][col] / (end - start + 1) - v["pre"][col] / (base[1] - base[0] + 1)
            out.append({"campaign": cid, "outcome": name, "did_overlap": gap(change.values, t, w)})
        else:
            m = (v["post"].trips > 0) & (v["pre"].trips > 0)
            change = (v["post"].spend[m] / v["post"].trips[m] - v["pre"].spend[m] / v["pre"].trips[m])
            out.append({"campaign": cid, "outcome": name + " (households shopping in both periods)",
                        "did_overlap": gap(change.values, t[m.values], w[m.values])})
    return out

def no_earlier_campaign(hw, camp, desc, cid):
    """Restrict both groups to households that had not been mailed anything before this campaign."""
    start = desc[desc.campaign_id == cid].start_date.iloc[0]
    earlier = desc[(desc.start_date < start)].campaign_id
    seen = set(camp[camp.campaign_id.isin(earlier)].household_id)
    res = {"campaign": cid}
    for placebo in (False, True):
        X, t, pre, post = frame(hw, camp, desc, cid, placebo=placebo)
        m = ~X.index.isin(seen)
        key = "placebo" if placebo else "effect"
        res["mailed"], res["control"] = int(t[m].sum()), int((t[m] == 0).sum())
        est, _, lo, hi, _ = did_overlap(X[m], t[m], (post - pre)[m], B=1000)
        res.update({key: est, key + "_low": lo, key + "_high": hi})
    return res

def main():
    hw, camp, desc = tables()
    gaps = pd.concat([weekly_gaps(hw, camp, desc, c) for c in CAMPAIGNS])
    gaps.to_csv(OUT / "weekly_gaps.csv", index=False)
    g = gaps.groupby(["campaign", "period"], sort=False).gap.mean().unstack()
    g.to_csv(OUT / "gap_by_period.csv")
    o = pd.DataFrame([r for c in CAMPAIGNS for r in outcome_table(hw, camp, desc, c)])
    o.to_csv(OUT / "other_outcomes.csv", index=False)
    e = pd.DataFrame([no_earlier_campaign(hw, camp, desc, PRIMARY)])
    e.to_csv(OUT / "no_earlier_campaign.csv", index=False)
    x = pd.DataFrame([extra_lift(hw, camp, desc, c) for c in CAMPAIGNS])
    x.to_csv(OUT / "extra_after_mailing.csv", index=False)
    print(x, sep="\n\n")

if __name__ == "__main__":
    main()
