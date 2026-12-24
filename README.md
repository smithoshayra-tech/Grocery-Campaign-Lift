# Did the mailed campaigns lift grocery spend?

**Answer: no lift can be shown.** Households that were mailed spent $32 more per week than households that were not. Almost all of that is who was chosen to receive the mail. Among comparable households, the gap during the campaign ($5.65 a week) was the same as the gap in the eight weeks before it ($5.60).

**Recommendation: do not credit these sales to the mailing. Hold out a random group next time.** About 980 households per group would detect a $2 weekly lift with 80% power.

![Weekly gap between mailed and comparable households](outputs/figures/2_weekly_gap.png)

## What I tested
Data: the dunnhumby "Complete Journey" sample (2,469 households, 2017, 1.47 million raw transaction lines), from the CC0 R package [completejourney](https://github.com/bradleyboehmke/completejourney). The retailer chose who was mailed, so this is an observational study and not an experiment.

Main campaign: campaign 8 (8 May to 25 June 2017), 1,075 mailed households with a trip in the baseline and 1,190 households not mailed anything that overlapped it. Campaigns 13 and 18 repeat the test.

| Weekly spend difference per household | Campaign 8 | Campaign 13 | Campaign 18 |
|---|---|---|---|
| Mailed minus not mailed | $32.43 | $34.76 | $36.44 |
| Difference in differences, unweighted | -$4.02 | -$2.54 | -$0.15 |
| Difference in differences, comparable households | $2.22 | $2.96 | $3.65 |
| 95% interval | -$0.04 to $4.52 | $0.84 to $5.39 | $1.34 to $5.97 |
| **Same method before the campaign (should be $0)** | **$5.61** | **$4.94** | **$6.09** |
| Extra gap after mailing | $0.05 | $0.88 | $1.20 |
| 95% interval | -$2.52 to $2.29 | -$1.43 to $3.32 | -$1.11 to $3.70 |

Read on its own, the third row says campaigns 13 and 18 worked. The fifth row is why that is wrong: the same method finds a "lift" before the campaign exists.

The gap before the campaign is not only the result of earlier mailings. Among households that had received no earlier campaign (510 mailed, 955 not), the pre-campaign check still shows $4.02 (95% interval $1.20 to $6.82).

This does not prove the mailings did nothing. The intervals for the extra gap still allow a lift of a few dollars.

## Segments and targeting
- **k-means, four segments.** No segment with enough households in both groups shows a campaign estimate whose interval excludes zero. The highest-spend segment has only 23 unmailed households, so it cannot be tested.
- **Random forest for coupon redemption.** Trained on campaigns 8 and 13, tested on the later campaign 18. ROC AUC 0.844, against 0.840 for a simple rule based on past coupon use. Contacting the top 20% reaches 129 of 214 redeemers with the forest and 130 with the rule. **Use the rule.** Redeeming a coupon is not the same as spending more because of it.

![Targeting](outputs/figures/6_targeting.png)

## How it was checked
- Household-week table built in SQL (DuckDB) and rebuilt in pandas: identical totals.
- Raw and unweighted estimates recomputed in SQL: identical.
- Raw, unweighted, weighted and placebo estimates replicated in base R: within $0.01.
- Weighted, random-forest-weighted, matched, single-campaign and capped estimates are all reported, not only the favourable one.

## Limits
- One retailer sample from 2017. It shows a method, not how any particular grocer's customers behave.
- Weighting balances measured behaviour only. The placebo shows something unmeasured remains.
- Household level only. No store-level test, store profit, margin or mailing cost.
- Fuel and coupon/miscellaneous lines are excluded from spend.
- Households with no trip in the baseline are left out.
- The data does not say whether a mailing was opened.

## Files
- `dashboard.html`: interactive summary. Download it and open it in a browser.
- `docs/report.md`: one-page write-up for a marketing team
- `docs/test_design.md`: the randomized test I would run next
- `docs/definitions.md`: every metric and rule
- `docs/ai_use.md`: how AI was used
- `sql/`, `src/`, `r/`: code; `outputs/`: results and figures

## Run it
```
pip install -r requirements.txt
./run_all.sh        # needs git and R
```
