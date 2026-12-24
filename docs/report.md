# Campaign measurement review

**For:** marketing leadership. **Question:** did mailed campaigns raise what households spent?

## Bottom line
We cannot show that they did. Do not report the raw mailed-versus-unmailed gap as campaign results.

## Why
1. Mailed households spent $32 more a week than unmailed households during campaign 8.
2. They were already heavier and more frequent shoppers before it.
3. After comparing households with matching history, the gap during the campaign was $5.65. In the eight weeks before the campaign it was $5.60.
4. Campaigns 13 and 18 show the same pattern. Their extra gap after mailing is $0.88 and $1.20, and both intervals include zero.

## What to do
1. **Hold out a random group** from the next campaign (see `test_design.md`).
2. **Report lift against that holdout only.**
3. **For coupon targeting, rank by past coupon use.** A random forest was no better on a later campaign.
4. **Ask how households are chosen today.** If selection follows recent spending, any before-and-after comparison will overstate or blur results.

## What would change the answer
A randomized holdout showing higher spend in the mailed group, large enough to cover mailing and discount cost. Cost and margin are not in this data.
