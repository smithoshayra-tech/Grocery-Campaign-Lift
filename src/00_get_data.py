"""Download the dunnhumby "Complete Journey" tables from the CC0 R package completejourney."""
import pathlib, shutil, subprocess, tempfile

DATA = pathlib.Path(__file__).resolve().parents[1] / "data"
FILES = ["transactions.rds", "products.rda", "campaigns.rda", "campaign_descriptions.rda",
         "coupon_redemptions.rda", "demographics.rda"]

if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    if not all((DATA / f).exists() for f in FILES):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["git", "clone", "--depth", "1",
                            "https://github.com/bradleyboehmke/completejourney.git", tmp], check=True)
            for f in FILES:
                shutil.copy(pathlib.Path(tmp) / "data" / f, DATA / f)
    print("data ready")
