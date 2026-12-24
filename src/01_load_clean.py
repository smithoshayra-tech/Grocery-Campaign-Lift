"""Load raw tables into DuckDB, apply logged cleaning rules, build the SQL layer."""
import pathlib
import duckdb, pandas as pd, pyreadr

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA, OUT = ROOT / "data", ROOT / "outputs"

def load(name):
    return list(pyreadr.read_r(str(DATA / name)).values())[0]

def main():
    OUT.mkdir(exist_ok=True)
    db = DATA / "journey.duckdb"
    db.unlink(missing_ok=True)
    con = duckdb.connect(str(db))
    tables = {"raw_transactions": "transactions.rds", "products": "products.rda",
              "campaigns": "campaigns.rda", "campaign_descriptions": "campaign_descriptions.rda",
              "coupon_redemptions": "coupon_redemptions.rda", "demographics": "demographics.rda"}
    for table, f in tables.items():
        df = load(f)
        for c in df.select_dtypes("category"):
            df[c] = df[c].astype(str)
        con.register("tmp", df)
        con.execute(f"CREATE TABLE {table} AS SELECT * FROM tmp")
        con.unregister("tmp")

    for sql in sorted((ROOT / "sql").glob("0*.sql")):
        con.execute(sql.read_text())

    log = con.execute("SELECT * FROM cleaning_log ORDER BY step").df()
    log.to_csv(OUT / "cleaning_log.csv", index=False)

    # Independent check: rebuild the household-week table in pandas and compare with SQL.
    raw, prod = load("transactions.rds"), load("products.rda")
    m = raw.merge(prod[["product_id", "department", "product_category"]], on="product_id", how="left")
    ts = pd.to_datetime(m.transaction_timestamp)
    keep = ((ts >= "2017-01-02") & (ts < "2018-01-01")
            & ~m.department.isin(["FUEL", "COUPON"])
            & (m.product_category.fillna("") != "COUPON/MISC ITEMS")
            & (m.sales_value > 0))
    k = m[keep]
    sql = con.execute("SELECT SUM(spend) s, SUM(trips) t, COUNT(*) n FROM household_week").df().iloc[0]
    week = (pd.to_datetime(k.transaction_timestamp).dt.normalize() - pd.Timestamp("2017-01-02")).dt.days // 7
    py_n = k.assign(w=week).groupby(["household_id", "w"]).ngroups
    py_t = k.assign(w=week).groupby(["household_id", "w"]).basket_id.nunique().sum()
    check = pd.DataFrame({"measure": ["spend", "trips", "household_weeks_with_purchase"],
                          "sql": [sql.s, sql.t, sql.n], "pandas": [k.sales_value.sum(), py_t, py_n]})
    check["difference"] = (check.sql - check.pandas).round(4)
    check.to_csv(OUT / "sql_vs_pandas.csv", index=False)
    assert check.difference.abs().max() < 0.01, check
    print(log.to_string(index=False)); print(check.to_string(index=False))

if __name__ == "__main__":
    main()
