"""How large a randomized holdout would need to be, using variation seen in unmailed households."""
import numpy as np, pandas as pd
from scipy.stats import norm
from sklearn.linear_model import LinearRegression
from common import *

def main():
    hw, camp, desc = tables()
    X, t, pre, post = frame(hw, camp, desc, PRIMARY)
    c = t == 0
    resid = post[c] - LinearRegression().fit(X[c], post[c]).predict(X[c])
    sd = {"Compare spend during campaign only": post[c].std(ddof=1),
          "Difference in differences": (post - pre)[c].std(ddof=1),
          "Adjust for pre-period behaviour": resid.std(ddof=len(FEATURES) + 1)}
    z = norm.ppf(.975) + norm.ppf(.80)
    rows = [{"analysis": name, "weekly_sd": s, "lift_to_detect": d,
             "households_per_group": int(np.ceil(2 * (z * s / d) ** 2))}
            for name, s in sd.items() for d in (1, 2, 3, 5)]
    res = pd.DataFrame(rows); res.to_csv(OUT / "power.csv", index=False)
    print(res.to_string(index=False))

if __name__ == "__main__":
    main()
