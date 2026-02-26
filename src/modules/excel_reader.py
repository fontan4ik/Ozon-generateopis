"""Excel input reading and validation."""

import pandas as pd
from pathlib import Path
from typing import List, Dict, Tuple, Any

from src.exceptions import PipelineStepError
from src.utils import ensure_dir


class InputExcelReader:
    """Reader for input Excel file."""

    REQUIRED_COLUMNS = ["ozon_sku", "name", "category"]

    def __init__(self, file_path: Path):
        """Initialize reader with file path."""
        self.file_path = file_path
        self._df = None

    def read(self) -> pd.DataFrame:
        """Read Excel file and return DataFrame."""
        if not self.file_path.exists():
            raise PipelineStepError(
                "input_read",
                f"Input file not found: {self.file_path}",
                {"file_path": str(self.file_path)}
            )

        try:
            self._df = pd.read_excel(self.file_path)
            return self._df
        except Exception as e:
            raise PipelineStepError(
                "input_read",
                f"Failed to read Excel file: {str(e)}",
                {"file_path": str(self.file_path)}
            ) from e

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
