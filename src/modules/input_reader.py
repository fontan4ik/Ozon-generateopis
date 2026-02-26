"""Input file reading and validation (Excel and CSV)."""

import pandas as pd
from pathlib import Path
from typing import List, Dict, Tuple, Any

from src.exceptions import PipelineStepError
from src.utils import ensure_dir


class InputReader:
    """Reader for input Excel or CSV file."""

    REQUIRED_COLUMNS = ["ozon_sku", "name", "type"]

    COLUMN_MAPPINGS = {
        "ozon_sku": ["ozon_sku", "SKU", "Артикул"],
        "name": ["name", "Название товара"],
        "type": ["type", "Тип"]
    }

    def __init__(self, file_path: Path):
        """Initialize reader with file path."""
        self.file_path = file_path
        self._df = None

    def read(self) -> pd.DataFrame:
        """Read Excel or CSV file and return DataFrame."""
        if not self.file_path.exists():
            raise PipelineStepError(
                "input_read",
                f"Input file not found: {self.file_path}",
                {"file_path": str(self.file_path)}
            )

        try:
            suffix = self.file_path.suffix.lower()
            if suffix == ".csv":
                with open(self.file_path, "r", encoding="utf-8-sig") as f:
                    header = f.readline().strip()
                    if ";" in header:
                        sep = ";"
                    else:
                        sep = ","
                self._df = pd.read_csv(
                    self.file_path,
                    sep=sep,
                    encoding="utf-8-sig"
                )
            elif suffix in [".xlsx", ".xls"]:
                self._df = pd.read_excel(self.file_path)
            else:
                raise PipelineStepError(
                    "input_read",
                    f"Unsupported file format: {suffix}. Expected .csv, .xlsx, or .xls",
                    {"file_path": str(self.file_path)}
                )

            self._map_columns()
            return self._df
        except Exception as e:
            raise PipelineStepError(
                "input_read",
                f"Failed to read input file: {str(e)}",
                {"file_path": str(self.file_path)}
            ) from e

    def _map_columns(self) -> None:
        """Map file columns to standard format."""
        column_mapping = {}
        available_columns = [col.strip() for col in self._df.columns]

        for target_col, source_options in self.COLUMN_MAPPINGS.items():
            for source_col in source_options:
                if source_col in available_columns:
                    column_mapping[source_col] = target_col
                    break

        if column_mapping:
            self._df = self._df.rename(columns=column_mapping)

    def validate(self) -> List[Tuple[int, str]]:
        """Validate DataFrame and return list of (row_index, error_message)."""
        errors = []

        for col in self.REQUIRED_COLUMNS:
            if col not in self._df.columns:
                errors.append((-1, f"Missing required column: '{col}'"))

        if errors:
            return errors

        for idx, row in self._df.iterrows():
            for col in self.REQUIRED_COLUMNS:
                value = row[col]
                if pd.isna(value) or (isinstance(value, str) and not value.strip()):
                    errors.append((idx, f"Row {idx + 2}: Empty value in column '{col}'"))

        duplicates = self._df[self._df.duplicated(["ozon_sku"], keep=False)]
        if not duplicates.empty:
            for sku in duplicates["ozon_sku"].unique():
                count = len(duplicates[duplicates["ozon_sku"] == sku])
                errors.append((-1, f"Duplicate SKU '{sku}' found {count} times"))

        return errors

    def get_rows(self) -> List[Dict[str, Any]]:
        """Get all rows as list of dictionaries."""
        return self._df.to_dict("records")

    def get_row(self, index: int) -> Dict[str, Any]:
        """Get row at specific index."""
        return self._df.iloc[index].to_dict()

    def save_prepared(self, output_path: Path) -> None:
        """Save normalized data to CSV."""
        ensure_dir(output_path.parent)
        self._df.to_csv(output_path, index=False, encoding="utf-8")
