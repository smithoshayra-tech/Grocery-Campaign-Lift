# Definitions and rules

## Data
- **Spend:** `sales_value` on kept lines. Week 0 starts Monday 2 January 2017.
- **Excluded:** 1 January 2017, transactions after 31 December 2017, fuel, coupon/miscellaneous and coupon-department lines, zero-value lines. Counts are in `docs/cleaning_log.md`.
- **Trip:** a distinct basket. **Basket value:** spend divided by trips.

## Groups
- **Mailed:** on the campaign's household list.
- **Not mailed:** not on the list of this campaign or any campaign whose dates overlap it.
- Both need at least one trip in the baseline.

## Periods
- **Baseline:** the 18 weeks before the campaign's start week.
- **Campaign:** start week to end week.
- **Placebo (pre-campaign check):** match on weeks -18 to -9, then treat weeks -8 to -1 as if they were the campaign.

## Features (baseline only)
weekly spend, weekly trips, basket value, share of weeks active, private-label share of spend, discount share, coupon discount per week, departments per active week, weeks since last trip, and spend trend (second half minus first half).

## Estimates
- **Difference in differences:** mailed change in weekly spend minus not-mailed change.
- **Overlap weights:** from a logistic regression of mailing on the features. Mailed households get weight 1 - p and others p. This balances feature means exactly, and describes households that could plausibly have been in either group, not all households.
- **95% intervals:** 1,000 bootstrap resamples of households, weights refitted each time.
- **Extra gap after mailing:** placebo weights; campaign-period gap minus the gap in weeks -8 to -1. It assumes the pre-campaign gap would have stayed the same.

## Model
- **Target:** household redeemed at least one coupon from the campaign.
- **Train:** campaigns 8 and 13. **Test:** campaign 18. Features use only data before each campaign starts. Many households appear in both.
- **Rule:** past redemptions, with coupon discount per week as the tie-breaker.

## Segments
k-means on log-scaled, standardized baseline behaviour. Four segments were chosen to be usable; k=2 scores higher on silhouette (`outputs/kmeans_choice.csv`).
