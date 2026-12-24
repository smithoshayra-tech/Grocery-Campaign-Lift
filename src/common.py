"""Shared pieces: groups, pre-period features, weights and estimators."""
import pathlib
import duckdb, numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
DAY0 = pd.Timestamp("2017-01-02")          # Monday of week 0
PRE_WEEKS, PLACEBO_WEEKS = 18, 8
CAMPAIGNS = {"8": "Spring (May-Jun)", "13": "Late summer (Aug-Sep)", "18": "Holiday (Oct-Dec)"}
PRIMARY = "8"                               # first large campaign: least earlier contamination
FEATURES = ["weekly_spend", "weekly_trips", "basket_value", "active_share", "private_share",
            "discount_share", "coupon_per_week", "departments", "recency_weeks", "spend_trend"]

def connect():
    return duckdb.connect(str(ROOT / "data" / "journey.duckdb"), read_only=True)

def tables():
    con = connect()
    hw = con.execute("SELECT * FROM household_week").df()
    camp = con.execute("SELECT * FROM campaigns").df()
    desc = con.execute("SELECT * FROM campaign_descriptions").df()
    desc["start_date"] = pd.to_datetime(desc.start_date); desc["end_date"] = pd.to_datetime(desc.end_date)
    return hw, camp, desc

def windows(desc, cid):
    """Week numbers [first, last] of the campaign."""
    r = desc[desc.campaign_id == cid].iloc[0]
    return (r.start_date - DAY0).days // 7, (r.end_date - DAY0).days // 7

def features(hw, first, last):
    """Household behaviour between week first and week last inclusive."""
    w = hw[(hw.week_no >= first) & (hw.week_no <= last)]
    n = last - first + 1
    g = w.groupby("household_id")
    s = g[["spend", "trips", "private_spend", "discount", "coupon_discount"]].sum()
    f = pd.DataFrame(index=s.index)
    f["weekly_spend"] = s.spend / n
    f["weekly_trips"] = s.trips / n
    f["basket_value"] = s.spend / s.trips
    f["active_share"] = g.week_no.nunique() / n
    f["private_share"] = s.private_spend / s.spend
    f["discount_share"] = s.discount / (s.spend + s.discount)
    f["coupon_per_week"] = s.coupon_discount / n
    f["departments"] = g.departments.mean()
    f["recency_weeks"] = last - g.week_no.max()
    half = first + n // 2
    late = w[w.week_no >= half].groupby("household_id").spend.sum() / (last - half + 1)
    early = w[w.week_no < half].groupby("household_id").spend.sum() / (half - first)
    f["spend_trend"] = late.reindex(f.index).fillna(0) - early.reindex(f.index).fillna(0)
    return f.fillna(0)

def groups(camp, desc, cid, households, only_this=False):
    """Treated = mailed cid. Control = not mailed cid or any campaign overlapping its window."""
    r = desc[desc.campaign_id == cid].iloc[0]
    overlap = desc[(desc.start_date <= r.end_date) & (desc.end_date >= r.start_date)].campaign_id
    mailed = set(camp[camp.campaign_id == cid].household_id)
    contaminated = set(camp[camp.campaign_id.isin(overlap)].household_id)
    other = set(camp[camp.campaign_id.isin(overlap[overlap != cid])].household_id)
    treated = mailed - other if only_this else mailed
    t = pd.Series(np.nan, index=households)
    t[t.index.isin(treated)] = 1
    t[~t.index.isin(contaminated)] = 0
    return t.dropna().astype(int)

def weekly_mean(hw, ids, first, last):
    w = hw[(hw.week_no >= first) & (hw.week_no <= last)]
    return (w.groupby("household_id").spend.sum().reindex(ids).fillna(0) / (last - first + 1))

def propensity(X, t, model=None):
    Z = StandardScaler().fit_transform(X)
    model = model or LogisticRegression(C=1e6, max_iter=5000)
    return model.fit(Z, t).predict_proba(Z)[:, 1]

def overlap_weights(p, t):
    return np.where(t == 1, 1 - p, p)

def wmean(y, w):
    return np.sum(y * w) / np.sum(w)

def gap(y, t, w):
    return wmean(y[t == 1], w[t == 1]) - wmean(y[t == 0], w[t == 0])

def smd(x, t, w):
    a, b = x[t == 1], x[t == 0]
    pooled = np.sqrt((a.var() + b.var()) / 2)          # unweighted spread, weighted means
    return (wmean(a, w[t == 1]) - wmean(b, w[t == 0])) / pooled if pooled > 0 else 0.0

def frame(hw, camp, desc, cid, placebo=False, only_this=False):
    """Features from the baseline only, outcome change = window weekly spend - baseline weekly spend."""
    start, end = windows(desc, cid)
    base_first, base_last = max(0, start - PRE_WEEKS), start - 1
    win_first, win_last = start, end
    if placebo:                                        # pretend the campaign ran before it did
        base_last = start - 1 - PLACEBO_WEEKS
        win_first, win_last = start - PLACEBO_WEEKS, start - 1
    X = features(hw, base_first, base_last)
    t = groups(camp, desc, cid, X.index, only_this)
    X = X.loc[t.index]
    pre = weekly_mean(hw, t.index, base_first, base_last)
    post = weekly_mean(hw, t.index, win_first, win_last)
    return X, t.values, pre.values, post.values

def did_overlap(X, t, change, B=0, seed=1, model=None):
    """Overlap-weighted difference in differences; bootstrap over households refits the weights."""
    w = overlap_weights(propensity(X, t, model), t)
    est = gap(change, t, w)
    if not B:
        return est, w
    rng = np.random.default_rng(seed)
    idx1, idx0 = np.where(t == 1)[0], np.where(t == 0)[0]
    boots = []
    for _ in range(B):
        i = np.concatenate([rng.choice(idx1, len(idx1)), rng.choice(idx0, len(idx0))])
        wi = overlap_weights(propensity(X.iloc[i], t[i], model), t[i])
        boots.append(gap(change[i], t[i], wi))
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return est, w, lo, hi, np.std(boots)
