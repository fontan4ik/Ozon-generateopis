"""Daily Excel report manager."""

import pandas as pd
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from src.exceptions import PipelineStepError
from src.status import (
    STATUS_OK, STATUS_OK_READY_TO_UPLOAD, is_success_status
)
from src.utils import ensure_dir


class DailyReport:
    """Manager for daily Excel progress report."""

    COLUMNS = [
        "ozon_sku",
        "name",
        "category",
        "status",
        "started_at",
        "finished_at",
        "competitor_skus",
        "competitor_sellers",
        "mpstats_csv_path",
        "keywords_count",
        "description_path",
        "ozon_api_status",
        "error",
    ]

    def __init__(self, date_str: str, output_dir: Path):
        """Initialize daily report for given date."""
        self.date_str = date_str
        self.file_path = output_dir / f"daily_{date_str}.xlsx"
        self._df = None
        self._load_or_create()

    def _load_or_create(self) -> None:
        """Load existing report or create new one."""
        if self.file_path.exists():
            try:
                self._df = pd.read_excel(self.file_path)
            except Exception as e:
                raise PipelineStepError(
                    "report_load",
                    f"Failed to load daily report: {str(e)}",
                    {"file_path": str(self.file_path)}
                ) from e
        else:
            self._df = pd.DataFrame(columns=self.COLUMNS)
            self._save()

    def _save(self) -> None:
        """Save report to Excel file."""
        ensure_dir(self.file_path.parent)
        self._df.to_excel(self.file_path, index=False)

    def get_row(self, ozon_sku: str) -> Optional[Dict[str, Any]]:
        """Get row for specific SKU."""
        rows = self._df[self._df["ozon_sku"] == ozon_sku]
        if rows.empty:
            return None
        return rows.iloc[0].to_dict()

    def is_sku_completed(self, ozon_sku: str) -> bool:
        """Check if SKU is already successfully processed."""
        row = self.get_row(ozon_sku)
        if row is None:
            return False
        return is_success_status(row.get("status", ""))

    def start_sku(self, ozon_sku: str, name: str, category: str) -> None:
        """Start processing a new SKU."""
        if self.get_row(ozon_sku) is None:
            new_row = {col: "" for col in self.COLUMNS}
            new_row.update({
                "ozon_sku": ozon_sku,
                "name": name,
                "category": category,
                "status": "IN_PROGRESS",
                "started_at": datetime.now().isoformat(),
            })
            self._df = pd.concat([self._df, pd.DataFrame([new_row])], ignore_index=True)
            self._save()

    def update_sku(
        self,
        ozon_sku: str,
        status: str = None,
        finished_at: bool = False,
        competitor_skus: str = None,
        competitor_sellers: str = None,
        mpstats_csv_path: str = None,
        keywords_count: int = None,
        description_path: str = None,
        ozon_api_status: str = None,
        error: str = None,
    ) -> None:
        """Update SKU progress."""
        idx = self._df[self._df["ozon_sku"] == ozon_sku].index
        if idx.empty:
            return

        idx = idx[0]

        if status is not None:
            self._df.at[idx, "status"] = status

        if finished_at:
            self._df.at[idx, "finished_at"] = datetime.now().isoformat()

        if competitor_skus is not None:
            self._df.at[idx, "competitor_skus"] = competitor_skus

        if competitor_sellers is not None:
            self._df.at[idx, "competitor_sellers"] = competitor_sellers

        if mpstats_csv_path is not None:
            self._df.at[idx, "mpstats_csv_path"] = mpstats_csv_path

        if keywords_count is not None:
            self._df.at[idx, "keywords_count"] = keywords_count

        if description_path is not None:
            self._df.at[idx, "description_path"] = description_path

        if ozon_api_status is not None:
            self._df.at[idx, "ozon_api_status"] = ozon_api_status

        if error is not None:
            current_error = self._df.at[idx, "error"]
            if current_error:
                self._df.at[idx, "error"] = f"{current_error}; {error}"
            else:
                self._df.at[idx, "error"] = error

        self._save()

    def get_all_skus(self) -> list:
        """Get list of all SKUs in report."""
        return self._df["ozon_sku"].tolist()

    def get_summary(self) -> Dict[str, int]:
        """Get summary statistics."""
        total = len(self._df)
        success = len(self._df[self._df["status"] == STATUS_OK])
        ready = len(self._df[self._df["status"] == STATUS_OK_READY_TO_UPLOAD])
        errors = len(self._df[self._df["error"].notna() & (self._df["error"] != "")])

        return {
            "total": total,
            "success": success,
            "ready_to_upload": ready,
            "errors": errors,
            "pending": total - success - ready - errors,
        }
