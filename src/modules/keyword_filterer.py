"""MPSTATS CSV parsing and keyword filtering."""

from pathlib import Path
from typing import List, Set
import pandas as pd

from src.exceptions import PipelineStepError


class KeywordFilterer:
    """Parses MPSTATS CSV and filters keywords by frequency."""

    MIN_FREQUENCY = 2000

    def __init__(self, csv_path):
        """Initialize filter with CSV path (accepts str or Path)."""
        self.csv_path = Path(csv_path) if isinstance(csv_path, str) else csv_path
        self._df = None

    def load_csv(self) -> pd.DataFrame:
        """Load MPSTATS file with auto-detection (CSV or Excel)."""
        try:
            # Detect file format by extension
            file_ext = self.csv_path.suffix.lower()

            if file_ext in ['.xlsx', '.xls']:
                # Read Excel file
                self._df = pd.read_excel(self.csv_path)
            elif file_ext == '.csv':
                # Read CSV file
                self._df = pd.read_csv(
                    self.csv_path,
                    sep=";",
                    encoding="utf-8-sig"
                )
            else:
                # Try Excel first (most common), then CSV
                try:
                    self._df = pd.read_excel(self.csv_path)
                except Exception:
                    self._df = pd.read_csv(
                        self.csv_path,
                        sep=";",
                        encoding="utf-8-sig"
                    )

            return self._df
        except Exception as e:
            raise PipelineStepError(
                "mpstats_file_read_fail",
                f"Failed to read MPSTATS file: {str(e)}",
                {"file_path": str(self.csv_path)}
            ) from e

    def validate_columns(self) -> List[str]:
        """Validate that required columns exist."""
        errors = []
        required = ["Запрос", "Частота WB"]

        for col in required:
            if col not in self._df.columns:
                errors.append(f"Missing required column: '{col}'")

        return errors

    def normalize_frequency(self) -> pd.DataFrame:
        """Normalize 'Частота WB' column to numeric, treating empty/text as 0."""
        try:
            self._df["Частота WB"] = pd.to_numeric(
                self._df["Частота WB"],
                errors="coerce"
            ).fillna(0).astype(int)
            return self._df
        except Exception as e:
            raise PipelineStepError(
                "mpstats_frequency_parse_fail",
                f"Failed to normalize frequency column: {str(e)}",
                {}
            ) from e

    def filter_by_frequency(self) -> pd.DataFrame:
        """Filter rows where 'Частота WB' >= MIN_FREQUENCY."""
        filtered = self._df[self._df["Частота WB"] >= self.MIN_FREQUENCY]
        return filtered

    def extract_unique_keywords(self, df: pd.DataFrame = None) -> List[str]:
        """Extract unique keywords from provided dataframe (or self._df if not provided)."""
        if df is None:
            df = self._df
        keywords_series = df["Запрос"].dropna()
        unique_keywords = keywords_series.unique().tolist()
        return unique_keywords

    def process(self) -> List[str]:
        """Complete processing pipeline: load, validate, normalize, filter."""
        # Load file first
        self.load_csv()

        errors = self.validate_columns()
        if errors:
            error_msg = "\n".join(errors)
            raise PipelineStepError(
                "mpstats_bad_format",
                f"MPSTATS file validation failed:\n{error_msg}",
                {"errors": errors}
            )

        self.normalize_frequency()

        filtered_df = self.filter_by_frequency()

        if filtered_df.empty:
            return []

        # Extract keywords from FILTERED dataframe (fix!)
        keywords = self.extract_unique_keywords(filtered_df)
        return keywords

    def save_keywords(self, output_path: Path, keywords: List[str]) -> None:
        """Save filtered keywords to text file."""
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, "w", encoding="utf-8") as f:
            for keyword in keywords:
                f.write(f"{keyword}\n")

    def get_statistics(self) -> dict:
        """Get statistics about the filtering process."""
        total_count = len(self._df) if self._df is not None else 0
        filtered_count = self._df[self._df["Частота WB"] >= self.MIN_FREQUENCY].shape[0] if self._df is not None else 0

        return {
            "total_rows": total_count,
            "filtered_rows": filtered_count,
            "min_frequency": self.MIN_FREQUENCY
        }
