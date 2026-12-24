"""Static charts, one finding per figure. All values are read from outputs/."""
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import *

BLUE, ORANGE, GREY, INK = "#257de0", "#f47230", "#8a8a8a", "#191919"
FIG = ROOT / "outputs" / "figures"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left",
                     "axes.edgecolor": GREY, "text.color": INK, "figure.dpi": 160, "savefig.bbox": "tight"})

def read(n): return pd.read_csv(OUT / n, dtype={"campaign": str})
def save(f, name): f.savefig(FIG / name); plt.close(f)
def title(ax, t, sub):
    ax.set_title(t, pad=24)
    ax.text(0, 1.02, sub, transform=ax.transAxes, color="#666666", fontsize=9, va="bottom")

def main():
    FIG.mkdir(parents=True, exist_ok=True)
    res = read("campaign_results.csv"); r8 = res.set_index("campaign").loc["8"]

    f, ax = plt.subplots(figsize=(8, 3.6))
    vals = [r8.naive_gap, r8.did_unweighted, r8.did_overlap, r8.placebo]
    labs = ["Mailed minus not mailed", "Change vs change (unweighted)", "Change vs change (comparable households)",
            "Same method BEFORE the mailing"]
    y = np.arange(4)[::-1]
    ax.barh(y, vals, color=[GREY, GREY, BLUE, ORANGE], height=.6)
    ax.set_yticks(y, labs); ax.axvline(0, color=INK, lw=.8)
    for yy, v in zip(y, vals):
        ax.text(v + (.6 if v >= 0 else -.6), yy, f"${v:,.2f}".replace("$-", "-$"), va="center", ha="left" if v >= 0 else "right")
    ax.set_xlim(-10, 39); ax.set_xlabel("Weekly spend difference per household ($)")
    title(ax, "The $32 gap is not campaign lift", "Campaign 8, May to June 2017")
    save(f, "1_naive_vs_fair.png")

    g = read("weekly_gaps.csv")
    f, axes = plt.subplots(3, 1, figsize=(8, 7.2), sharex=True, sharey=True)
    for ax, (cid, label) in zip(axes, CAMPAIGNS.items()):
        d = g[g.campaign == cid]
        ax.axvspan(-PLACEBO_WEEKS - .5, -.5, color=ORANGE, alpha=.10, lw=0)
        ax.axvspan(-.5, d.week.max() + .5, color=BLUE, alpha=.10, lw=0)
        ax.axhline(0, color=INK, lw=.8); ax.plot(d.week, d.gap, color=INK, lw=2, marker="o", ms=3.5)
        for per, col in [("before mailing", ORANGE), ("campaign", BLUE)]:
            s = d[d.period == per]; ax.hlines(s.gap.mean(), s.week.min(), s.week.max(), color=col, lw=2.5, ls="--")
            ax.text(s.week.mean(), -7, f"average ${s.gap.mean():.2f}", ha="center", color=INK, fontsize=9)
        ax.set_title(f"Campaign {cid}: {label}", fontsize=10); ax.set_ylim(-9, 16)
    axes[1].set_ylabel("Mailed minus comparable households ($ per week)")
    axes[2].set_xlabel("Weeks relative to campaign start (orange: before mailing, blue: campaign)")
    f.suptitle("The gap opens before the campaign is mailed", x=.02, ha="left", fontweight="bold")
    f.tight_layout(); save(f, "2_weekly_gap.png")

    x = read("extra_after_mailing.csv")
    f, ax = plt.subplots(figsize=(8, 2.8)); y = np.arange(len(x))[::-1]
    ax.errorbar(x.extra_after_mailing, y, xerr=[x.extra_after_mailing - x.low, x.high - x.extra_after_mailing],
                fmt="o", color=BLUE, capsize=4, lw=2, ms=8)
    ax.axvline(0, color=INK, lw=.8); ax.set_yticks(y, [f"Campaign {c}" for c in x.campaign])
    for yy, v in zip(y, x.extra_after_mailing): ax.text(v, yy + .18, f"${v:.2f}", ha="center", fontsize=9)
    ax.set_ylim(-.5, len(x) - .4); ax.set_xlabel("Extra weekly spend after mailing ($, 95% interval)")
    title(ax, "No campaign shows a clear extra lift after mailing", "Gap during campaign minus gap in the 8 weeks before")
    save(f, "3_extra_after_mailing.png")

    b = read("balance.csv"); b = b[b.campaign == "8"]
    f, ax = plt.subplots(figsize=(8, 4.2)); y = np.arange(len(b))[::-1]
    ax.scatter(b.smd_before.abs(), y, color=ORANGE, s=45, label="Before weighting")
    ax.scatter(b.smd_after.abs(), y, color=BLUE, s=45, label="After overlap weighting")
    ax.axvline(.1, color=GREY, ls=":"); ax.set_yticks(y, [s.replace("_", " ") for s in b.feature])
    ax.set_xlabel("Absolute standardized mean difference (dotted line: 0.1)"); ax.legend(frameon=False)
    title(ax, "Weighting makes the groups comparable on what was measured", "Campaign 8, pre-campaign behaviour")
    save(f, "4_balance.png")

    s = read("segment_effects.csv"); s = s[s.effect.notna()]
    f, ax = plt.subplots(figsize=(8, 3.4)); y = np.arange(len(s))[::-1].astype(float)
    for col, off, c, lab in [("placebo", .13, ORANGE, "Before mailing (check)"), ("effect", -.13, BLUE, "Campaign period")]:
        ax.errorbar(s[col], y + off, xerr=[s[col] - s[col + "_low"], s[col + "_high"] - s[col]], fmt="o",
                    color=c, capsize=3, lw=2, ms=7, label=lab)
    ax.axvline(0, color=INK, lw=.8); ax.set_yticks(y, [f"Segment {i}" for i in s.segment])
    ax.set_xlabel("Weekly spend difference ($, 95% interval)"); ax.legend(frameon=False, loc="lower right")
    title(ax, "No segment shows a lift that survives the check", "Segment 1 omitted: only 23 unmailed households")
    save(f, "5_segments.png")

    m = read("model_scores_18.csv")
    f, ax = plt.subplots(figsize=(8, 4.2)); n = len(m); share = np.arange(n + 1) / n
    for name, c, ls in [("Random forest", BLUE, "-"), ("Rule: past coupon use", ORANGE, "--")]:
        order = np.argsort(-m[name].values, kind="stable")
        ax.plot(share, np.r_[0, m.redeemed.values[order].cumsum()] / m.redeemed.sum(), color=c, ls=ls, lw=2, label=name)
    ax.plot([0, 1], [0, 1], color=GREY, lw=1, label="Random order"); ax.legend(frameon=False, loc="lower right")
    ax.set_xlabel("Share of mailed households contacted"); ax.set_ylabel("Share of redeemers reached")
    title(ax, "A simple rule targets as well as the random forest", "Out-of-time test on campaign 18")
    save(f, "6_targeting.png")

    p = read("power.csv")
    f, ax = plt.subplots(figsize=(8, 3.8))
    for (name, d), c, mk in zip(p.groupby("analysis", sort=False), [GREY, ORANGE, BLUE], ["o", "s", "D"]):
        ax.plot(d.lift_to_detect, d.households_per_group, color=c, marker=mk, lw=2, label=name)
    ax.set_yscale("log"); ax.set_yticks([200, 500, 1000, 2000, 5000, 10000], ["200", "500", "1,000", "2,000", "5,000", "10,000"])
    ax.set_xlabel("Smallest lift worth detecting ($ per household per week)"); ax.set_ylabel("Households per group")
    ax.legend(frameon=False)
    title(ax, "What a randomized test would need", "80% power, two-sided 5% level, variation from unmailed households")
    save(f, "7_power.png")

if __name__ == "__main__":
    main()
