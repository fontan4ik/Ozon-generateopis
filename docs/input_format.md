# Input File Format (CSV/Excel)

This document describes the required format for input files. Both CSV and Excel formats are supported.

## Supported Formats

- **CSV** - Comma or semicolon separated (`.csv`)
- **Excel** - Binary format (`.xlsx`, `.xls`)

## Required Columns

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| `ozon_sku` | string | Your product SKU on Ozon (identifier) | `SKU001`, `123456` |
| `name` | string | Product name for SEO description generation | `Wireless Mouse` |
| `category` | string | Search category for finding competitors on Ozon | `мыши компьютерные` |

### Alternative Column Names (Ozon Seller CSV)

If you're uploading CSV from Ozon Seller (`seller_products-seller-*.csv`), the pipeline automatically maps:

| Standard Column | Ozon Seller Columns |
|----------------|---------------------|
| `ozon_sku` | `SKU` or `Артикул` |
| `name` | `Название товара` |
| `category` | `Категория` |

## Validation Rules

1. **All columns are required** - Empty values will cause validation failure
2. **Automatic column mapping** - Both standard and Ozon Seller column names are supported
3. **No duplicate SKUs** - Each `ozon_sku` must be unique in the file

## CSV Format

### Separator Detection
- Pipeline automatically detects comma (`,`) or semicolon (`;`) separator
- Encoding: `UTF-8` with BOM marker (`utf-8-sig`)

### Example CSV (Comma separated)
```csv
ozon_sku,name,category
SKU001,Wireless Mouse,мыши компьютерные
SKU002,USB-C Hub,хабы usb
SKU003,Keyboard,клавиатуры беспроводные
```

### Example CSV (Semicolon separated)
```csv
ozon_sku;name;category
SKU001;Wireless Mouse;мыши компьютерные
SKU002;USB-C Hub;хабы usb
SKU003;Keyboard;клавиатуры беспроводные
```

## Excel Format

### Example Input

| ozon_sku | name | category |
|----------|------|----------|
| TEST001 | Wireless Mouse | мыши компьютерные |
| TEST002 | USB-C Hub | хабы usb |
| TEST003 | Keyboard | клавиатуры беспроводные |

## Converting Seller CSV to Pipeline Format

**Note:** Starting from version 1.1, the pipeline automatically supports Ozon Seller CSV files with native column names (`SKU`, `Название товара`, `Категория`). No manual conversion is required - simply upload the `seller_products-seller-*.csv` file directly to the web UI or CLI.

If you prefer to use standard column names, you can still convert manually:

```bash
python scripts/convert_seller_csv.py [path/to/seller_products.csv]
```

This creates `data/in/input.csv` with:
- Columns: `SKU` → `ozon_sku`, `Название товара` → `name`, `Категория` → `category`
- Filters out rows with `SKU=0`
- Removes rows with empty values

## Processing Order

Rows are processed sequentially in the order they appear in the file.

## Skip Logic

- If `daily_<date>.xlsx` contains `status=OK` for a SKU, it will be skipped on subsequent runs the same day
- Use `--limit` to test with first N rows only

## Running Pipeline

### With CSV Input
```bash
python -m src.main --input-file data/in/input.csv --limit 2 --no-upload
```

### With Excel Input
```bash
python -m src.main --input-file data/in/input.xlsx --limit 2 --no-upload
```

## Troubleshooting

- **File not found**: Check path is relative to project root
- **Missing columns**: Verify headers match exactly (case-sensitive)
- **Empty values**: All cells must have values, even if just whitespace (will be trimmed)
- **CSV parsing error**: Check if separator is detected correctly (comma vs semicolon)
