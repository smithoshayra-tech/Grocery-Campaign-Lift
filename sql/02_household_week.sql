-- One row per household per week with a purchase. Week 0 starts Monday 2 January 2017.
CREATE TABLE household_week AS
SELECT household_id,
       CAST(FLOOR(date_diff('day', DATE '2017-01-02', CAST(transaction_timestamp AS DATE)) / 7) AS INTEGER) AS week_no,
       SUM(sales_value)                                        AS spend,
       COUNT(DISTINCT basket_id)                               AS trips,
       COUNT(*)                                                AS line_count,
       SUM(CASE WHEN brand = 'Private' THEN sales_value END)   AS private_spend,
       SUM(retail_disc + coupon_disc)                          AS discount,
       SUM(coupon_disc)                                        AS coupon_discount,
       COUNT(DISTINCT department)                              AS departments
FROM lines
GROUP BY 1, 2;
