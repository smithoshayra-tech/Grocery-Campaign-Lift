-- Flag every raw line with the first rule that removes it, so the log adds up exactly.
CREATE TABLE flagged AS
SELECT t.*, p.department, p.product_category, p.brand,
  CASE
    WHEN t.transaction_timestamp <  TIMESTAMP '2017-01-02' THEN '1 partial first week (1 Jan 2017)'
    WHEN t.transaction_timestamp >= TIMESTAMP '2018-01-01' THEN '2 outside calendar year 2017'
    WHEN p.department = 'FUEL' OR p.product_category = 'COUPON/MISC ITEMS' THEN '3 fuel and coupon/misc lines (units are not items)'
    WHEN p.department = 'COUPON' THEN '4 coupon department lines'
    WHEN t.sales_value <= 0 THEN '5 zero-value lines'
  END AS removal_reason
FROM raw_transactions t LEFT JOIN products p USING (product_id);

CREATE TABLE lines AS SELECT * FROM flagged WHERE removal_reason IS NULL;

CREATE TABLE cleaning_log AS
SELECT '0 raw transaction lines' AS step, COUNT(*) AS line_count, ROUND(SUM(sales_value),2) AS sales FROM raw_transactions
UNION ALL SELECT removal_reason, COUNT(*), ROUND(SUM(sales_value),2) FROM flagged WHERE removal_reason IS NOT NULL GROUP BY 1
UNION ALL SELECT '9 lines kept', COUNT(*), ROUND(SUM(sales_value),2) FROM lines;
