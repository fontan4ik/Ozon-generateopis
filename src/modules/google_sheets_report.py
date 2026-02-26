"""Google Sheets integration for progress tracking."""

import gspread
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional, List, Set

from src.exceptions import PipelineStepError
from src.status import is_success_status


class GoogleSheetsReport:
    """Google Sheets progress reporter.

    Replaces DailyReport with cloud-based tracking.
    All operations are wrapped in try/except to prevent pipeline interruption.
    """

    COLUMNS = [
        "sku",
        "name",
        "category",
        "status",
        "started_at",
        "finished_at",
        "has_description",  # New column for filtering completed items
        "competitor_skus",
        "competitor_sellers",
        "keywords_count",
        "error",
    ]

    # Columns for the "Completed" worksheet with finished SKUs
    COMPLETED_COLUMNS = [
        "sku",
        "name",
        "category",
        "completed_at",
        "keywords_count",
        "competitor_skus",
    ]

    def __init__(
        self,
        credentials_path: str,
        spreadsheet_id: str,
        worksheet_name: str = "Sheet1",
        enabled: bool = True,
        sync_completed_realtime: bool = True
    ):
        """Initialize Google Sheets client.

        Args:
            credentials_path: Path to service account credentials JSON
            spreadsheet_id: Google Spreadsheet ID
            worksheet_name: Name of worksheet/tab (default: "Sheet1")
            enabled: If False, all operations become no-ops (for testing/fallback)
            sync_completed_realtime: If True, update Completed worksheet in real-time.
                                    If False, call sync_completed() manually at end.
        """
        self.credentials_path = credentials_path
        self.spreadsheet_id = spreadsheet_id
        self.worksheet_name = worksheet_name
        self.enabled = enabled
        self.sync_completed_realtime = sync_completed_realtime

        self._buffer: List[Dict] = []  # Buffer for batch updates
        self._sku_to_row: Dict[str, int] = {}  # Cache: SKU -> row number
        self._completed_skus: Dict[str, Dict] = {}  # Cache of completed SKUs for Completed sheet

        if not self.enabled:
            print("Google Sheets reporting is disabled")
            return

        # Verify credentials file exists
        if not Path(credentials_path).exists():
            print(f"Warning: Google credentials file not found: {credentials_path}")
            print("Google Sheets reporting will be disabled")
            self.enabled = False
            return

        try:
            # Authorize via service account
            gc = gspread.service_account(filename=credentials_path)
            self.sh = gc.open_by_key(spreadsheet_id)

            # Get or create main worksheet
            try:
                self.ws = self.sh.worksheet(worksheet_name)
                print(f"✓ Connected to existing worksheet: {worksheet_name}")
            except gspread.exceptions.WorksheetNotFound:
                self.ws = self.sh.add_worksheet(
                    title=worksheet_name,
                    rows=1000,
                    cols=len(self.COLUMNS)
                )
                self._init_header()
                print(f"✓ Created new worksheet: {worksheet_name}")

            # Get or create "Completed" worksheet
            try:
                self.ws_completed = self.sh.worksheet("Completed")
                # Load existing completed SKUs into cache
                self._load_completed_cache()
                print(f"✓ Connected to Completed worksheet")
            except gspread.exceptions.WorksheetNotFound:
                self.ws_completed = self.sh.add_worksheet(
                    title="Completed",
                    rows=1000,
                    cols=len(self.COMPLETED_COLUMNS)
                )
                self._init_completed_header()
                print(f"✓ Created new worksheet: Completed")

            print(f"✓ Google Sheets fully connected: {worksheet_name} + Completed")
        except Exception as e:
            print(f"✗ Failed to initialize Google Sheets: {e}")
            print("  Continuing without Google Sheets reporting")
            self.enabled = False

    def _init_header(self):
        """Create header row."""
        if not self.enabled:
            return
        try:
            self.ws.update("A1", [self.COLUMNS])
        except Exception as e:
            print(f"Failed to create header: {e}")

    def _init_completed_header(self):
        """Create header row for Completed worksheet."""
        if not self.enabled:
            return
        try:
            self.ws_completed.update("A1", [self.COMPLETED_COLUMNS])
        except Exception as e:
            print(f"Failed to create Completed header: {e}")

    def _load_completed_cache(self):
        """Load existing completed SKUs from Completed worksheet into cache."""
        if not self.enabled:
            return
        try:
            records = self.ws_completed.get_all_records()
            for record in records:
                sku = record.get("sku")
                if sku:
                    self._completed_skus[sku] = record
            print(f"Loaded {len(self._completed_skus)} completed SKUs from cache")
        except Exception as e:
            print(f"Failed to load completed cache: {e}")

    def _add_to_completed(
        self,
        sku: str,
        name: str,
        category: str,
        keywords_count: int,
        competitor_skus: str = ""
    ):
        """Add SKU to Completed worksheet."""
        if not self.enabled:
            return

        # Check if already in completed
        if sku in self._completed_skus:
            return

        try:
            new_row = [
                sku,
                name,
                category,
                datetime.now().isoformat(),
                keywords_count,
                competitor_skus,
            ]
            self.ws_completed.append_row(new_row)
            self._completed_skus[sku] = {
                "sku": sku,
                "name": name,
                "category": category,
                "completed_at": datetime.now().isoformat(),
                "keywords_count": keywords_count,
                "competitor_skus": competitor_skus,
            }
            print(f"Added to Completed: {sku}")
        except Exception as e:
            print(f"Failed to add to Completed: {e}")

    def _find_row_by_sku(self, sku: str) -> Optional[int]:
        """Find row number by SKU (2-indexed, skipping header)."""
        if not self.enabled:
            return None

        # Check cache first
        if sku in self._sku_to_row:
            return self._sku_to_row[sku]

        try:
            # Search in spreadsheet
            cell = self.ws.find(sku, in_column=1)
            if cell:
                self._sku_to_row[sku] = cell.row
                return cell.row
        except Exception as e:
            print(f"Failed to find SKU {sku}: {e}")

        return None

    def is_sku_completed(self, sku: str) -> bool:
        """Check if SKU has description (has_description = TRUE)."""
        if not self.enabled:
            return False

        try:
            row = self._find_row_by_sku(sku)
            if row is None:
                return False

            # Read "has_description" column (index 6, column G)
            has_desc = self.ws.cell(row, 7).value
            return has_desc == "TRUE" or has_desc == "Да" or has_desc is True
        except Exception as e:
            print(f"Failed to check SKU completion: {e}")
            return False

    def start_sku(self, sku: str, name: str, category: str) -> None:
        """Start processing new SKU - append new row."""
        if not self.enabled:
            return

        try:
            # Check if already exists
            if self._find_row_by_sku(sku):
                print(f"  [Google Sheets] SKU {sku} already exists, skipping create")
                return

            # Store name and category for later use in Completed sheet
            self._sku_to_row[f"{sku}_name"] = name
            self._sku_to_row[f"{sku}_category"] = category

            # Append new row
            new_row = [
                sku,
                name,
                category,
                "IN_PROGRESS",
                datetime.now().isoformat(),
                "",  # finished_at
                "",  # has_description
                "", "", "", "", ""  # other fields
            ]

            self.ws.append_row(new_row)
            print(f"  [Google Sheets] ✓ Started SKU {sku}")
            # Update cache (append adds to end, so row count + 1)
            # Note: this is approximate, will be corrected on next _find_row_by_sku
            self._sku_to_row[sku] = len(self._sku_to_row) + 2
        except Exception as e:
            print(f"✗ [Google Sheets] Failed to start SKU {sku}: {e}")

    def update_sku(
        self,
        sku: str,
        status: str = None,
        finished_at: bool = False,
        has_description: bool = False,
        competitor_skus: str = None,
        competitor_sellers: str = None,
        keywords_count: int = None,
        error: str = None,
    ) -> None:
        """Update SKU progress (buffered)."""
        if not self.enabled:
            return

        row = self._find_row_by_sku(sku)
        if row is None:
            print(f"  [Google Sheets] ✗ SKU {sku} not found for update (row=None)")
            return

        # Buffer updates
        update_count = 0
        if status:
            self._buffer.append({"row": row, "col": 4, "value": status})  # status
            update_count += 1

        if finished_at:
            self._buffer.append({
                "row": row,
                "col": 6,
                "value": datetime.now().isoformat()
            })  # finished_at
            update_count += 1

        if has_description:
            self._buffer.append({"row": row, "col": 7, "value": "Да"})  # has_description
            update_count += 1

            # Add to Completed worksheet in real-time
            if self.sync_completed_realtime:
                name = self._sku_to_row.get(f"{sku}_name", "")
                category = self._sku_to_row.get(f"{sku}_category", "")
                self._add_to_completed(
                    sku=sku,
                    name=name,
                    category=category,
                    keywords_count=keywords_count or 0,
                    competitor_skus=competitor_skus or ""
                )

        if competitor_skus:
            self._buffer.append({"row": row, "col": 8, "value": competitor_skus})
            update_count += 1

        if competitor_sellers:
            self._buffer.append({"row": row, "col": 9, "value": competitor_sellers})
            update_count += 1

        if keywords_count is not None:
            self._buffer.append({"row": row, "col": 10, "value": keywords_count})
            update_count += 1

        if error:
            self._buffer.append({"row": row, "col": 11, "value": error})
            update_count += 1

        if update_count > 0:
            print(f"  [Google Sheets] Buffered {update_count} update(s) for SKU {sku}")

        # Flush when buffer reaches 10 updates
        if len(self._buffer) >= 10:
            self.flush()

    def flush(self) -> None:
        """Flush buffered updates to Google Sheets."""
        if not self.enabled or not self._buffer:
            return

        try:
            # Format for batch_update
            cells = [[u["row"], u["col"], u["value"]] for u in self._buffer]
            self.ws.update(cells)
            self._buffer = []
        except Exception as e:
            print(f"Failed to flush updates: {e}")
            self._buffer = []  # Clear buffer even on failure

    def get_row(self, sku: str) -> Optional[Dict[str, Any]]:
        """Get row data for SKU."""
        if not self.enabled:
            return None

        try:
            row = self._find_row_by_sku(sku)
            if row is None:
                return None

            values = self.ws.row_values(row)
            return dict(zip(self.COLUMNS, values))
        except Exception as e:
            print(f"Failed to get row for SKU {sku}: {e}")
            return None

    def get_all_skus(self) -> List[str]:
        """Get list of all SKUs in report."""
        if not self.enabled:
            return []

        try:
            # Get all values in first column (skip header)
            col_values = self.ws.col_values(1)[1:]  # Skip header
            return [v for v in col_values if v]  # Filter empty
        except Exception as e:
            print(f"Failed to get all SKUs: {e}")
            return []

    def get_summary(self) -> Dict[str, int]:
        """Get summary statistics."""
        if not self.enabled:
            return {"total": 0, "success": 0, "ready_to_upload": 0, "errors": 0, "pending": 0}

        try:
            # Get all records
            records = self.ws.get_all_records()

            total = len(records)
            with_desc = sum(1 for r in records if r.get("has_description") in ("Да", "TRUE", True))
            with_errors = sum(1 for r in records if r.get("error"))

            return {
                "total": total,
                "success": with_desc,  # Items with description are considered successful
                "ready_to_upload": with_desc,
                "errors": with_errors,
                "pending": total - with_desc - with_errors,
            }
        except Exception as e:
            print(f"Failed to get summary: {e}")
            return {"total": 0, "success": 0, "ready_to_upload": 0, "errors": 0, "pending": 0}

    def sync_completed(self) -> None:
        """Sync all completed SKUs from main sheet to Completed worksheet.

        This method scans the main worksheet for SKUs with has_description=True
        and ensures they're in the Completed worksheet. Use this at the end of
        a pipeline run if sync_completed_realtime=False.
        """
        if not self.enabled:
            return

        try:
            # Get all records from main sheet
            records = self.ws.get_all_records()

            synced_count = 0
            for record in records:
                sku = record.get("sku")
                has_desc = record.get("has_description")

                # Skip if no description or already in completed
                if not sku or has_desc not in ("Да", "TRUE", True):
                    continue
                if sku in self._completed_skus:
                    continue

                # Add to completed
                self._add_to_completed(
                    sku=sku,
                    name=record.get("name", ""),
                    category=record.get("category", ""),
                    keywords_count=record.get("keywords_count", 0) or 0,
                    competitor_skus=record.get("competitor_skus", "") or ""
                )
                synced_count += 1

            if synced_count > 0:
                print(f"Synced {synced_count} completed SKUs to Completed worksheet")
        except Exception as e:
            print(f"Failed to sync completed SKUs: {e}")

    def get_completed_skus(self) -> List[Dict[str, Any]]:
        """Get list of all completed SKUs from Completed worksheet.

        Returns:
            List of dicts with keys: sku, name, category, completed_at, keywords_count, competitor_skus
        """
        if not self.enabled:
            return []

        try:
            return list(self._completed_skus.values())
        except Exception as e:
            print(f"Failed to get completed SKUs: {e}")
            return []

    def get_completed_sku_list(self) -> List[str]:
        """Get simple list of completed SKU numbers.

        Useful for filtering or processing completed items.
        """
        return list(self._completed_skus.keys())

    def get_plan_worksheet_skus(
        self,
        worksheet_name: str = "План описаний",
        skip_ready: bool = True
    ) -> List[Dict[str, Any]]:
        """Read SKUs from the plan worksheet (e.g., "План описаний").

        Args:
            worksheet_name: Name of the worksheet containing the plan (default: "План описаний")
            skip_ready: Skip SKUs that are already marked as ready (default: True)

        Returns:
            List of dicts with keys: ozon_sku, name, type (or empty dict if worksheet not found)
        """
        if not self.enabled:
            return []

        try:
            # Try to get the plan worksheet
            plan_ws = self.sh.worksheet(worksheet_name)

            # Get all records from the worksheet
            records = plan_ws.get_all_records()

            # Get ready SKUs if we need to skip them
            ready_skus = set()
            if skip_ready:
                ready_skus = self.get_ready_skus(worksheet_name)

            skus = []
            for record in records:
                # Map columns based on user's description
                # Columns: "Артикул Ozon", "Product ID", "SKU" (use SKU for API!), "Barcode", "Название товара", etc.
                # IMPORTANT: Use "SKU" column (3rd), not "Артикул" which has "25637-10" format
                ozon_sku = record.get("SKU") or record.get("Артикул Ozon") or record.get("Артикул")
                name = record.get("Название товара") or record.get("Название") or ""

                # Try to find type/category column
                product_type = (
                    record.get("Тип") or
                    record.get("Категория") or
                    record.get("Category") or
                    ""
                )

                if ozon_sku:  # Only include rows with SKU
                    sku_str = str(ozon_sku)

                    # Skip if already marked as ready
                    if skip_ready and sku_str in ready_skus:
                        continue

                    skus.append({
                        "ozon_sku": sku_str,
                        "name": name,
                        "type": product_type
                    })

            skipped_count = len(ready_skus) if skip_ready else 0
            print(f"✓ Loaded {len(skus)} SKUs from worksheet '{worksheet_name}' (skipped {skipped_count} ready)")
            return skus

        except gspread.exceptions.WorksheetNotFound:
            print(f"  Worksheet '{worksheet_name}' not found, returning empty list")
            return []
        except Exception as e:
            print(f"✗ Failed to read from worksheet '{worksheet_name}': {e}")
            return []

    def update_plan_readiness(
        self,
        sku: str,
        status: str,
        worksheet_name: str = "План описаний"
    ) -> bool:
        """Update the 'Готовность' column for a specific SKU in the plan worksheet.

        Args:
            sku: The SKU to update
            status: The status to set (e.g., "✅ Готово", "⏳ В работе", "❌ Ошибка")
            worksheet_name: Name of the worksheet (default: "План описаний")

        Returns:
            True if successful, False otherwise
        """
        if not self.enabled:
            return False

        try:
            # Get the plan worksheet
            plan_ws = self.sh.worksheet(worksheet_name)

            # Get header row to find column indices
            header = plan_ws.row_values(1)

            # Find column indices
            sku_col = None
            readiness_col = None

            for idx, col_name in enumerate(header, start=1):  # 1-indexed
                # IMPORTANT: Check "SKU" first (3rd column), not "Артикул" (1st column with "25637-10" format)
                if col_name in ["SKU", "Артикул Ozon", "Артикул"]:
                    sku_col = idx
                elif col_name == "Готовность":
                    readiness_col = idx

            if sku_col is None:
                print(f"  ✗ Column 'SKU'/'Артикул Ozon'/'Артикул' not found in worksheet '{worksheet_name}'")
                return False

            if readiness_col is None:
                print(f"  ✗ Column 'Готовность' not found in worksheet '{worksheet_name}'")
                return False

            # Find the row with matching SKU
            all_skus = plan_ws.col_values(sku_col)
            target_row = None

            for row_idx, row_sku in enumerate(all_skus, start=1):  # 1-indexed
                if row_idx == 1:  # Skip header
                    continue
                if str(row_sku).strip() == str(sku).strip():
                    target_row = row_idx
                    break

            if target_row is None:
                print(f"  ✗ SKU '{sku}' not found in worksheet '{worksheet_name}'")
                return False

            # Update the readiness status
            plan_ws.update_cell(target_row, readiness_col, status)
            print(f"  ✓ [Google Sheets] Updated '{worksheet_name}'!R{target_row}C{readiness_col}: SKU {sku} → {status}")
            return True

        except gspread.exceptions.WorksheetNotFound:
            print(f"  ✗ Worksheet '{worksheet_name}' not found")
            return False
        except Exception as e:
            print(f"  ✗ Failed to update readiness for SKU {sku}: {e}")
            return False

    def bulk_mark_ready(
        self,
        skus: List[str],
        worksheet_name: str = "План описаний",
        status: str = "Готово"
    ) -> Dict[str, bool]:
        """Mark multiple SKUs as ready in the plan worksheet.

        Args:
            skus: List of SKU strings to mark as ready
            worksheet_name: Name of the worksheet (default: "План описаний")
            status: Status to set (default: "Готово")

        Returns:
            Dict mapping SKU to success status (True/False)
        """
        if not self.enabled:
            return {sku: False for sku in skus}

        results = {}
        for sku in skus:
            results[sku] = self.update_plan_readiness(sku, status, worksheet_name)

        success_count = sum(1 for v in results.values() if v)
        print(f"✓ Marked {success_count}/{len(skus)} SKUs as ready")
        return results

    def get_ready_skus(
        self,
        worksheet_name: str = "План описаний",
        ready_statuses: List[str] = None
    ) -> Set[str]:
        """Get set of SKUs that are already marked as ready.

        Args:
            worksheet_name: Name of the worksheet (default: "План описаний")
            ready_statuses: List of statuses that indicate "ready" (default: ["Готово"])

        Returns:
            Set of SKU strings that are ready
        """
        if not self.enabled:
            return set()

        if ready_statuses is None:
            ready_statuses = ["Готово", "готово", "Ready"]  # Support cases

        try:
            plan_ws = self.sh.worksheet(worksheet_name)

            # Get all records
            records = plan_ws.get_all_records()

            ready_skus = set()
            for record in records:
                # IMPORTANT: Use "SKU" column (3rd), not "Артикул" which has "25637-10" format
                ozon_sku = record.get("SKU") or record.get("Артикул Ozon") or record.get("Артикул")
                readiness = record.get("Готовность", "")

                if ozon_sku and any(status in readiness for status in ready_statuses):
                    ready_skus.add(str(ozon_sku))

            print(f"✓ Found {len(ready_skus)} ready SKUs in worksheet '{worksheet_name}'")
            return ready_skus

        except gspread.exceptions.WorksheetNotFound:
            print(f"  Worksheet '{worksheet_name}' not found")
            return set()
        except Exception as e:
            print(f"  ✗ Failed to get ready SKUs: {e}")
            return set()
