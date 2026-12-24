# Proposed test

| Step | Decision |
|---|---|
| Hypothesis | Mailing the campaign raises weekly grocery spend per household over the campaign window. |
| Design | Randomized holdout: mailed against not mailed. Households are the unit. |
| Selection | All households with a trip in the prior 18 weeks and eligible for the campaign. Randomize within spend segments, half to each group. |
| Execution | Same offer, same dates, about 8 weeks. No other campaign to one group and not the other. Freeze the assignment list before mailing. |
| Measurement | Primary: weekly grocery spend excluding fuel, adjusted for the household's pre-period behaviour. Secondary: trips, basket value, coupon redemption. Check balance, and check for a gap before the start date. |
| Report | Lift with 95% interval, cost of mailing and discounts, and a keep, change or stop decision. |

## Size
At 80% power and a two-sided 5% level, using variation among unmailed households in this sample:

| Lift to detect, $ per household per week | Households per group, adjusted analysis |
|---|---|
| 1 | 3,905 |
| 2 | 977 |
| 3 | 434 |
| 5 | 157 |

This sample has about 2,300 recently active households, so a half-and-half split could detect a $2 lift but not $1.

Decide the smallest lift that pays for the campaign before starting. That needs margin and mailing cost.

## If the offer can only vary by store
Randomize matched stores instead of households. Stores are fewer and more different from each other, so the test needs its own power calculation. This project does not do one.
