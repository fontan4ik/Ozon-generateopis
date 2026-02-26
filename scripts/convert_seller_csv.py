"""Convert seller products CSV to pipeline-ready format."""

import pandas as pd
from pathlib import Path
import sys

csv_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("seller_products-seller-142355-time-1769580918.csv")
output_path = Path("data/in/input.csv")

if not csv_path.exists():
    print(f"Error: Input CSV not found: {csv_path}")
    sys.exit(1)

print(f"Reading: {csv_path}")
df = pd.read_csv(csv_path, sep=";", encoding="utf-8-sig")

input_df = df[["SKU", "Название товара", "Категория"]].copy()
input_df.columns = ["ozon_sku", "name", "category"]

input_df = input_df.dropna(subset=["ozon_sku", "name", "category"])

initial_count = len(input_df)
input_df = input_df[input_df["ozon_sku"] != 0]
filtered_count = len(input_df)

output_path.parent.mkdir(parents=True, exist_ok=True)
input_df.to_csv(output_path, index=False, encoding="utf-8-sig")

print(f"Created: {output_path}")
print(f"Total rows: {len(input_df)}")
print(f"Filtered out: {initial_count - filtered_count} rows (SKU=0)")

with open(output_path.parent / "input_preview.txt", "w", encoding="utf-8") as f:
    f.write(f"Created {output_path} with {len(input_df)} rows\n\n")
    f.write("Sample rows:\n")
    f.write(input_df.head(3).to_string())

print("\nSample rows:")
print(input_df.head(3).to_string())
print("\nYou can now run:")
print(f"python -m src.main --input-file {output_path} --limit 2 --no-upload")
