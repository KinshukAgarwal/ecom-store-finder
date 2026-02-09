import pandas as pd
import os

parquet_dir = "./ecom_store_parquet"
csv_dir = "./ecom_store_csv"

os.makedirs(csv_dir, exist_ok=True)

files = sorted(f for f in os.listdir(parquet_dir) if f.endswith(".parquet"))

for f in files:
    parquet_path = os.path.join(parquet_dir, f)
    csv_path = os.path.join(csv_dir, f.replace(".parquet", ".csv"))

    df = pd.read_parquet(parquet_path)
    df.to_csv(csv_path, index=False, encoding="utf-8")

    print(f"✅ Converted {f} → CSV")
