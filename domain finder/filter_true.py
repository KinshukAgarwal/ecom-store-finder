import pandas as pd
import os

input_csv = "./ecom_store.csv"
output_csv = "./ecom_store_shopify_only.csv"

chunksize = 100_000  # safe size
header_written = False

# Remove output file if it already exists
if os.path.exists(output_csv):
    os.remove(output_csv)

for chunk in pd.read_csv(input_csv, chunksize=chunksize):
    # Assume the LAST column is the boolean flag
    flag_col = chunk.columns[-1]
    id_col = chunk.columns[0]

    # Filter rows where flag is True
    filtered = chunk[chunk[flag_col] == True]

    if filtered.empty:
        continue

    # Drop the flag column
    filtered = filtered.drop(columns=[flag_col])
    filtered = filtered.drop(columns=[id_col])

    # Write to output CSV
    filtered.to_csv(
        output_csv,
        mode="a",
        index=False,
        header=not header_written,
        encoding="utf-8"
    )

    header_written = True
    print(f"✅ Wrote {len(filtered)} rows")

print("🎉 Done! Shopify-only file created.")
