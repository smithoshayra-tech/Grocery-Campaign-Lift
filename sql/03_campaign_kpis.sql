-- Campaign KPIs by group and period, built independently of the Python code.
-- Baseline = the 18 weeks before the start week (fewer if the year starts later).
CREATE VIEW campaign_windows AS
SELECT campaign_id,
       CAST(start_date AS DATE) AS start_date, CAST(end_date AS DATE) AS end_date,
       CAST(FLOOR(date_diff('day', DATE '2017-01-02', CAST(start_date AS DATE)) / 7) AS INTEGER) AS first_week,
       CAST(FLOOR(date_diff('day', DATE '2017-01-02', CAST(end_date AS DATE)) / 7) AS INTEGER)   AS last_week
FROM campaign_descriptions
WHERE campaign_id IN ('8','13','18');

CREATE VIEW campaign_groups AS
WITH active AS (              -- households with at least one trip in the baseline
  SELECT DISTINCT w.campaign_id, h.household_id
  FROM campaign_windows w JOIN household_week h
    ON h.week_no BETWEEN GREATEST(0, w.first_week - 18) AND w.first_week - 1),
overlapping AS (              -- households mailed anything running during the window
  SELECT DISTINCT w.campaign_id, c.household_id
  FROM campaign_windows w
  JOIN campaign_descriptions d
    ON CAST(d.start_date AS DATE) <= w.end_date AND CAST(d.end_date AS DATE) >= w.start_date
  JOIN campaigns c ON c.campaign_id = d.campaign_id)
SELECT a.campaign_id, a.household_id,
       CASE WHEN m.household_id IS NOT NULL THEN 'mailed'
            WHEN o.household_id IS NULL THEN 'not mailed' END AS grp
FROM active a
LEFT JOIN campaigns m  ON m.campaign_id = a.campaign_id AND m.household_id = a.household_id
LEFT JOIN overlapping o ON o.campaign_id = a.campaign_id AND o.household_id = a.household_id;

CREATE VIEW campaign_kpis AS
WITH periods AS (
  SELECT campaign_id, 'baseline' AS period, GREATEST(0, first_week - 18) AS a, first_week - 1 AS b FROM campaign_windows
  UNION ALL SELECT campaign_id, 'campaign', first_week, last_week FROM campaign_windows),
totals AS (
  SELECT g.campaign_id, g.grp, p.period, g.household_id, p.b - p.a + 1 AS weeks,
         COALESCE(SUM(h.spend), 0) AS spend, COALESCE(SUM(h.trips), 0) AS trips
  FROM campaign_groups g
  JOIN periods p USING (campaign_id)
  LEFT JOIN household_week h ON h.household_id = g.household_id AND h.week_no BETWEEN p.a AND p.b
  WHERE g.grp IS NOT NULL
  GROUP BY ALL)
SELECT campaign_id, grp, period, COUNT(*) AS households,
       AVG(spend / weeks) AS weekly_spend_per_household,
       AVG(trips / weeks) AS weekly_trips_per_household,
       SUM(spend) / NULLIF(SUM(trips), 0) AS basket_value
FROM totals GROUP BY ALL;
