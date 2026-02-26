"""Create input.xlsx from seller products CSV."""

import pandas as pd
from pathlib import Path

csv_path = Path("seller_products-seller-142355-time-1769580918.csv")
output_path = Path("data/in/input.xlsx")

df = pd.read_csv(csv_path, sep=";", encoding="utf-8-sig")

input_df = df[["SKU", "Название товара", "Категория"]].copy()
input_df.columns = ["ozon_sku", "name", "category"]

input_df = input_df.dropna(subset=["ozon_sku", "name", "category"])

input_df = input_df[input_df["ozon_sku"] != 0]

output_path.parent.mkdir(parents=True, exist_ok=True)
input_df.to_excel(output_path, index=False, engine="openpyxl")

with open(output_path.parent / "input_preview.txt", "w", encoding="utf-8") as f:
    f.write(f"Created {output_path} with {len(input_df)} rows\n\n")
    f.write("Sample rows:\n")
    f.write(input_df.head(3).to_string())
