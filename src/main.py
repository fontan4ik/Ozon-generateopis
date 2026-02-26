"""Main entry point for Ozon automation pipeline."""

import argparse
import json
import os
import sys
import asyncio
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List

from dotenv import load_dotenv

from src.exceptions import PipelineStepError
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from src.modules.input_reader import InputReader
from src.modules.google_sheets_report import GoogleSheetsReport
from src.modules.keyword_filterer import KeywordFilterer
from src.modules.description_generator import DescriptionGenerator
from src.modules.ozon_api_client import OzonApiClient
from src.modules.ozon_selenium import find_unique_sellers
from mpstats_automation import run_mpstats_analysis
from src.status import STATUS_OK, STATUS_OZON_NO_RESULTS, STATUS_NOT_ENOUGH_COMPETITORS, STATUS_OZON_SKU_NOT_FOUND, STATUS_OZON_SELLER_NOT_FOUND
from src.utils import ensure_dir


def validate_env() -> None:
    """Validate that all required environment variables are set."""
    required_vars = ["OPENROUTER_API_KEY", "OZON_CLIENT_ID", "OZON_API_KEY", "CDP_URL"]
    missing = [var for var in required_vars if not os.getenv(var)]

    if missing:
        print(f"Error: Missing required environment variables: {', '.join(missing)}")
        print("Please create .env file from .env.example")
        sys.exit(1)


def setup_output_dirs() -> Path:
    """Create output directories (without date subfolder)."""
    base_dir = Path("data/out")
    (base_dir / "completed").mkdir(parents=True, exist_ok=True)
    (base_dir / "types").mkdir(parents=True, exist_ok=True)
    (base_dir / "reports").mkdir(parents=True, exist_ok=True)
    return base_dir


def log_event(log_file: Path, event: Dict[str, Any]) -> None:
    """Write an event to JSONL log file."""
    log_file.parent.mkdir(parents=True, exist_ok=True)
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")


def setup_sku_artifact_dir(ozon_sku: str) -> Path:
    """Create artifact directory for specific SKU in completed/ folder."""
    sku_dir = Path("data/out/completed") / str(ozon_sku)
    sku_dir.mkdir(parents=True, exist_ok=True)
    return sku_dir


async def process_category(
    product_type: str,
    log_file: Path,
    run_id: str
) -> tuple[list, list, str]:
    """Process product type once: find competitors and get keywords.

    Returns:
        tuple: (competitors, keywords, error_message or None)
    """
    start_time = datetime.now()

    # Create type directory in new structure
    type_dir = Path("data/out/types") / product_type.replace('/', '_')
    type_dir.mkdir(parents=True, exist_ok=True)

    # Check if we already have keywords for this type
    keywords_file = type_dir / "keywords.txt"
    if keywords_file.exists():
        print(f"\n{'='*60}")
        print(f"Reusing existing keywords for: {product_type}")
        print(f"{'='*60}")
        log_event(log_file, {
            "run_id": run_id,
            "type": product_type,
            "step": "keyword_reuse",
            "status": "reused",
            "keywords_file": str(keywords_file),
            "timestamp": datetime.now().isoformat()
        })

        with open(keywords_file, "r", encoding="utf-8") as f:
            keywords = [line.strip() for line in f if line.strip()]

        # Return empty competitors since we don't have them cached
        return [], keywords, None

    try:
        # Initialize Selenium WebDriver
        cdp_url = os.getenv("CDP_URL", "http://localhost:9222")
        options = Options()
        options.add_experimental_option('debuggerAddress', 'localhost:9222')
        driver = webdriver.Chrome(options=options)

        log_event(log_file, {
            "run_id": run_id,
            "type": product_type,
            "step": "type_start",
            "status": "started",
            "timestamp": datetime.now().isoformat()
        })

        print(f"\n{'='*60}")
        print(f"Processing type: {product_type}")
        print(f"{'='*60}")

        # Step 1: Find competitors on Ozon
        log_event(log_file, {
            "run_id": run_id,
            "type": product_type,
            "step": "ozon_search",
            "status": "started",
            "timestamp": datetime.now().isoformat()
        })

        print(f"[*] Searching Ozon for type: {product_type}")
        competitors = find_unique_sellers(driver, product_type, max_sellers=3, max_products=100)
        print(f"[*] Found {len(competitors)} competitors")

        log_event(log_file, {
            "run_id": run_id,
            "type": product_type,
            "step": "ozon_search",
            "status": "completed",
            "competitors_count": len(competitors),
            "timestamp": datetime.now().isoformat()
        })

        if len(competitors) < 3:
            error_msg = f"Found only {len(competitors)} unique sellers"
            print(f"[ERROR] {error_msg}")
            return [], [], error_msg

        # Extract competitor SKUs
        competitor_skus = [c['sku'] for c in competitors if c.get('sku')]

        # Step 2: Run MPStats analysis
        log_event(log_file, {
            "run_id": run_id,
            "type": product_type,
            "step": "mpstats_navigation",
            "status": "started",
            "timestamp": datetime.now().isoformat()
        })

        mpstats_result = run_mpstats_analysis(
            driver,
            skus=competitor_skus,
            output_dir=str(type_dir),
            enable_similar_products=True,
            enable_best_clusters=True
        )

        if not mpstats_result['success']:
            error_msg = mpstats_result.get('error', 'Unknown MPStats error')
            print(f"[ERROR] MPStats analysis failed: {error_msg}")
            return [], [], error_msg

        mpstats_csv_path = mpstats_result.get('download_file')

        log_event(log_file, {
            "run_id": run_id,
            "type": product_type,
            "step": "mpstats_download",
            "status": "completed",
            "timestamp": datetime.now().isoformat()
        })

        # Step 3: Filter keywords
        log_event(log_file, {
            "run_id": run_id,
            "type": product_type,
            "step": "keyword_filter",
            "status": "started",
            "timestamp": datetime.now().isoformat()
        })

        keyword_filterer = KeywordFilterer(mpstats_csv_path)
        keywords = keyword_filterer.process()

        # Save keywords to type directory
        keyword_filterer.save_keywords(type_dir / "keywords.txt", keywords)

        log_event(log_file, {
            "run_id": run_id,
            "type": product_type,
            "step": "keyword_filter",
            "status": "completed",
            "keywords_count": len(keywords),
            "timestamp": datetime.now().isoformat()
        })

        if not keywords:
            error_msg = "No keywords found after filtering"
            print(f"[ERROR] {error_msg}")
            return competitors, [], error_msg

        print(f"[OK] Type processed: {len(keywords)} keywords found")
        print(f"     Competitors: {competitor_skus}")
        print(f"     Keywords saved to: {type_dir / 'keywords.txt'}")

        log_event(log_file, {
            "run_id": run_id,
            "type": product_type,
            "step": "type_end",
            "status": "completed",
            "timestamp": datetime.now().isoformat()
        })

        return competitors, keywords, None

    except Exception as e:
        error_msg = str(e)
        print(f"[ERROR] Type processing failed: {error_msg}")
        log_event(log_file, {
            "run_id": run_id,
            "type": product_type,
            "step": "type_error",
            "status": "error",
            "error": error_msg,
            "timestamp": datetime.now().isoformat()
        })
        return [], [], error_msg


async def process_sku_with_keywords(
    ozon_sku: str,
    name: str,
    product_type: str,
    competitors: list,
    keywords: list,
    sku_dir: Path,
    report: GoogleSheetsReport,
    log_file: Path,
    run_id: str,
    worksheet_name: str = None
) -> str:
    """Process single SKU using pre-fetched competitors and keywords."""
    status = STATUS_OK
    error_message = None
    start_time = datetime.now()

    log_event(log_file, {
        "run_id": run_id,
        "ozon_sku": ozon_sku,
        "step": "sku_start",
        "status": "started",
        "timestamp": datetime.now().isoformat()
    })

    try:
        report.start_sku(ozon_sku, name, product_type)

        # Mark as "In progress" in plan worksheet if specified
        if worksheet_name:
            report.update_plan_readiness(
                ozon_sku,
                "В работе",
                worksheet_name
            )

        # Save competitor info to SKU directory
        ensure_dir(sku_dir)
        import json
        raw_path = sku_dir / "competitors_raw.json"
        with open(raw_path, "w", encoding="utf-8") as f:
            json.dump(competitors, f, ensure_ascii=False, indent=2)

        # Extract competitor info for report
        competitor_skus = [c['sku'] for c in competitors if c.get('sku')]
        competitor_sellers = [c['name'] for c in competitors if c.get('name')]

        report.update_sku(
            ozon_sku,
            competitor_skus=",".join(competitor_skus),
            competitor_sellers=",".join(competitor_sellers),
            keywords_count=len(keywords)
        )

        # Save keywords to SKU directory
        keywords_path = sku_dir / "keywords.txt"
        keywords_path.parent.mkdir(parents=True, exist_ok=True)
        with open(keywords_path, "w", encoding="utf-8") as f:
            for keyword in keywords:
                f.write(f"{keyword}\n")

        print(f"\n[*] Processing: {ozon_sku} - {name}")
        print(f"    Type: {product_type}")
        print(f"    Keywords: {len(keywords)} (from type cache)")

        # Generate description
        log_event(log_file, {
            "run_id": run_id,
            "ozon_sku": ozon_sku,
            "step": "description_generation",
            "status": "started",
            "timestamp": datetime.now().isoformat()
        })

        description_generator = DescriptionGenerator()
        description = await description_generator.generate(name, keywords)

        description_generator.save_description(sku_dir / "description.txt", description)

        log_event(log_file, {
            "run_id": run_id,
            "ozon_sku": ozon_sku,
            "step": "description_generation",
            "status": "completed",
            "duration_ms": int((datetime.now() - start_time).total_seconds() * 1000),
            "timestamp": datetime.now().isoformat()
        })

        report.update_sku(ozon_sku, has_description=True)

        # Upload to Ozon (always)
        log_event(log_file, {
            "run_id": run_id,
            "ozon_sku": ozon_sku,
            "step": "ozon_id_resolve",
            "status": "started",
            "timestamp": datetime.now().isoformat()
        })

        ozon_api_client = OzonApiClient()
        product_id, offer_id = ozon_api_client.resolve_product_id_from_sku(ozon_sku)

        log_event(log_file, {
            "run_id": run_id,
            "ozon_sku": ozon_sku,
            "step": "ozon_id_resolve",
            "status": "completed",
            "duration_ms": int((datetime.now() - start_time).total_seconds() * 1000),
            "timestamp": datetime.now().isoformat()
        })

        log_event(log_file, {
            "run_id": run_id,
            "ozon_sku": ozon_sku,
            "step": "ozon_api_upload",
            "status": "started",
            "timestamp": datetime.now().isoformat()
        })

        update_result = ozon_api_client.update_description(offer_id, description)

        if update_result["status"] == "OK":
            ozon_api_status = "OK"

            # Update plan worksheet with ready status
            if worksheet_name:
                report.update_plan_readiness(
                    ozon_sku,
                    "Готово",
                    worksheet_name
                )
        else:
            ozon_api_status = f"ERROR: {update_result.get('error', 'Unknown')}"

            # Update plan worksheet with error
            if worksheet_name:
                error_msg = update_result.get('error', 'Unknown')[:50]
                report.update_plan_readiness(
                    ozon_sku,
                    f"Ошибка: {error_msg}",
                    worksheet_name
                )

            report.update_sku(ozon_sku, status=ozon_api_status)

            log_event(log_file, {
                "run_id": run_id,
                "ozon_sku": ozon_sku,
                "step": "ozon_api_upload",
                "status": ozon_api_status,
                "duration_ms": int((datetime.now() - start_time).total_seconds() * 1000),
                "timestamp": datetime.now().isoformat()
            })

    except PipelineStepError as e:
        status = f"ERROR_{e.step.upper()}"
        error_message = e.message

        log_event(log_file, {
            "run_id": run_id,
            "ozon_sku": ozon_sku,
            "step": e.step,
            "status": "error",
            "error": e.message,
            "details": e.details,
            "timestamp": datetime.now().isoformat()
        })

        # Update plan worksheet with error
        if worksheet_name:
            report.update_plan_readiness(
                ozon_sku,
                f"Ошибка: {str(e.message)[:50]}",
                worksheet_name
            )

    except Exception as e:
        status = "ERROR_UNKNOWN"
        error_message = str(e)

        # Update plan worksheet with error
        if worksheet_name:
            report.update_plan_readiness(
                ozon_sku,
                f"Ошибка: {str(e)[:50]}",
                worksheet_name
            )

        log_event(log_file, {
            "run_id": run_id,
            "ozon_sku": ozon_sku,
            "step": "unknown_error",
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        })

    report.update_sku(
        ozon_sku,
        status=status,
        error=error_message or "",
        finished_at=True
    )

    log_event(log_file, {
        "run_id": run_id,
        "ozon_sku": ozon_sku,
        "step": "sku_end",
        "status": status,
        "timestamp": datetime.now().isoformat()
    })

    return status


async def main():
    """Main entry point for the pipeline."""
    parser = argparse.ArgumentParser(
        description="Ozon automation pipeline: Excel to Ozon UI to MPSTATS UI to OpenRouter to Ozon API"
    )
    parser.add_argument(
        "--input-file",
        type=str,
        required=False,
        help="Path to input file (CSV or Excel) with columns: ozon_sku, name, type (can be omitted with --from-google-sheet)"
    )
    parser.add_argument(
        "--date",
        type=str,
        default=datetime.now().strftime("%Y-%m-%d"),
        help="Custom date for output folders (default: today)"
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Process only N SKUs (for testing)"
    )
    parser.add_argument(
        "--sync-completed-end",
        action="store_true",
        help="Sync completed SKUs to Google Sheets at end (instead of real-time)"
    )
    parser.add_argument(
        "--from-google-sheet",
        type=str,
        nargs="?",
        const="План описаний",
        help="Read SKUs to process from Google Sheets worksheet (default: 'План описаний')"
    )
    parser.add_argument(
        "--skip-ready",
        action="store_true",
        help="Skip SKUs that are already marked as ready in Google Sheets"
    )
    parser.add_argument(
        "--mark-ready",
        type=str,
        metavar="SKUS",
        help="Comma-separated list of SKUs to mark as ready (e.g., '123456,789012')"
    )
    parser.add_argument(
        "--mark-ready-sheet",
        type=str,
        default="План описаний",
        help="Worksheet to mark SKUs as ready (default: 'План описаний')"
    )

    args = parser.parse_args()

    load_dotenv()

    # Handle --mark-ready flag (mark SKUs as ready and exit)
    if args.mark_ready:
        if not os.getenv("GOOGLE_SPREADSHEET_ID") or not os.getenv("GOOGLE_CREDENTIALS_PATH"):
            print("Error: --mark-ready requires Google Sheets credentials")
            print("Please set GOOGLE_SPREADSHEET_ID and GOOGLE_CREDENTIALS_PATH in .env")
            sys.exit(1)

        try:
            report = GoogleSheetsReport(
                credentials_path=os.getenv("GOOGLE_CREDENTIALS_PATH"),
                spreadsheet_id=os.getenv("GOOGLE_SPREADSHEET_ID"),
                worksheet_name=os.getenv("GOOGLE_WORKSHEET_NAME", "Progress"),
                enabled=True
            )

            # Parse SKUs
            skus_to_mark = [s.strip() for s in args.mark_ready.split(",") if s.strip()]

            print(f"[*] Marking {len(skus_to_mark)} SKUs as ready in '{args.mark_ready_sheet}'...")
            results = report.bulk_mark_ready(
                skus_to_mark,
                worksheet_name=args.mark_ready_sheet,
                status="Готово"
            )

            success_count = sum(1 for v in results.values() if v)
            failed_skus = [sku for sku, success in results.items() if not success]

            if success_count == len(skus_to_mark):
                print(f"[OK] All {success_count} SKUs marked as ready!")
                sys.exit(0)
            elif success_count > 0:
                print(f"[WARN] Marked {success_count}/{len(skus_to_mark)} SKUs")
                if failed_skus:
                    print(f"[ERROR] Not found: {', '.join(failed_skus)}")
                sys.exit(1)
            else:
                print("[ERROR] Failed to mark any SKUs. Check if they exist in the sheet.")
                sys.exit(1)

        except Exception as e:
            print(f"[ERROR] Failed to mark SKUs as ready: {e}")
            sys.exit(1)

    # Validate input source
    if not args.input_file and not args.from_google_sheet:
        print("Error: Either --input-file or --from-google-sheet must be specified")
        sys.exit(1)

    validate_env()

    date_str = args.date
    output_base_dir = setup_output_dirs()

    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    log_file = log_dir / f"run_{date_str}.jsonl"

    # Initialize Google Sheets reporter
    report = GoogleSheetsReport(
        credentials_path=os.getenv("GOOGLE_CREDENTIALS_PATH", "data/google_credentials.json"),
        spreadsheet_id=os.getenv("GOOGLE_SPREADSHEET_ID", ""),
        worksheet_name=os.getenv("GOOGLE_WORKSHEET_NAME", "Sheet1"),
        enabled=bool(os.getenv("GOOGLE_SPREADSHEET_ID")),
        sync_completed_realtime=not args.sync_completed_end  # Real-time by default
    )

    run_id = f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    log_event(log_file, {
        "run_id": run_id,
        "step": "pipeline_start",
        "status": "started",
        "timestamp": datetime.now().isoformat(),
        "args": vars(args)
    })

    # If not using --from-google-sheet, validate input file
    if not args.from_google_sheet:
        input_path = Path(args.input_file)
        if not input_path.exists():
            log_event(log_file, {
                "run_id": run_id,
                "step": "validation",
                "status": "error",
                "error": f"Input file not found: {input_path}"
            })
            sys.exit(1)

    print(f"Starting pipeline")
    print(f"Output directory: {output_base_dir}")
    print(f"Log file: {log_file}")

    if args.limit:
        print(f"Limited to {args.limit} SKU(s)")

    print("Mode: Upload to Ozon API enabled")

    # Handle --from-google-sheet flag
    if args.from_google_sheet:
        if not report.enabled:
            print("Error: --from-google-sheet requires Google Sheets to be enabled")
            print("Please check your GOOGLE_SPREADSHEET_ID configuration")
            sys.exit(1)

        print(f"\n[*] Reading SKUs from Google Sheets worksheet: '{args.from_google_sheet}'")
        plan_skus = report.get_plan_worksheet_skus(args.from_google_sheet, skip_ready=args.skip_ready)

        if not plan_skus:
            print(f"Error: No SKUs found in worksheet '{args.from_google_sheet}'")
            sys.exit(1)

        if args.skip_ready:
            print(f"[OK] Loaded {len(plan_skus)} SKUs from Google Sheets (ready SKUs skipped)")
        else:
            print(f"[OK] Loaded {len(plan_skus)} SKUs from Google Sheets")

        # Create a temporary CSV file for InputReader
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            import csv
            writer = csv.DictWriter(f, fieldnames=['ozon_sku', 'name', 'type'])
            writer.writeheader()
            writer.writerows(plan_skus)
            temp_input_path = f.name

        input_path = Path(temp_input_path)
        print(f"[INFO] Created temporary input file: {input_path}")

    try:
        reader = InputReader(input_path)
        reader.read()

        errors = reader.validate()
        if errors:
            for idx, error in errors:
                print(f"Validation error: {error}")
            log_event(log_file, {
                "run_id": run_id,
                "step": "validation",
                "status": "error",
                "error": f"Validation failed with {len(errors)} errors"
            })
            sys.exit(1)

        prepared_csv = output_base_dir / "reports" / f"prepared_{date_str}.csv"
        reader.save_prepared(prepared_csv)
        print(f"Saved prepared data to: {prepared_csv}")

        rows = reader.get_rows()
        if args.limit:
            rows = rows[:args.limit]
            print(f"Processing first {args.limit} SKU(s) for testing")

        total_skus = len(rows)
        success_count = 0
        error_count = 0

        # Group products by type
        from collections import defaultdict
        types_data = defaultdict(list)
        for row in rows:
            types_data[row["type"]].append(row)

        print(f"\n[INFO] Found {len(types_data)} unique types:")
        for typ, prods in types_data.items():
            print(f"   - {typ}: {len(prods)} product(s)")

        # Process each type once
        type_cache = {}  # type -> (competitors, keywords)

        for product_type, products in types_data.items():
            # Process type: find competitors and keywords
            competitors, keywords, error_msg = await process_category(
                product_type,
                log_file,
                run_id
            )

            if error_msg:
                # Type processing failed - mark all products with error
                for product in products:
                    ozon_sku = product["ozon_sku"]
                    name = product["name"]
                    report.start_sku(ozon_sku, name, product_type)
                    report.update_sku(
                        ozon_sku,
                        status="ERROR_TYPE",
                        error=error_msg
                    )
                    error_count += 1
                continue

            # Cache competitors and keywords for this type
            type_cache[product_type] = (competitors, keywords)

            # Process all products in this type using cached data
            for i, product in enumerate(products, 1):
                ozon_sku = product["ozon_sku"]
                name = product["name"]

                sku_dir = setup_sku_artifact_dir(str(ozon_sku))

                print(f"\n  [{i}/{len(products)}] Processing: {ozon_sku} - {name}")

                status = await process_sku_with_keywords(
                    ozon_sku,
                    name,
                    product_type,
                    competitors,
                    keywords,
                    sku_dir,
                    report,
                    log_file,
                    run_id,
                    worksheet_name=args.from_google_sheet if args.from_google_sheet else None
                )

                if status == STATUS_OK:
                    success_count += 1
                else:
                    error_count += 1

        # Flush any pending Google Sheets updates
        report.flush()

        # Sync completed SKUs if not real-time mode
        if args.sync_completed_end and report.enabled:
            print("\nSyncing completed SKUs to Google Sheets...")
            report.sync_completed()

        summary = report.get_summary()
        log_event(log_file, {
            "run_id": run_id,
            "step": "run_summary",
            "status": "completed",
            "timestamp": datetime.now().isoformat(),
            "summary": summary
        })

        print(f"\n{'='*50}")
        print("Pipeline completed")
        print(f"{'='*50}")
        print(f"Total SKUs: {summary['total']}")
        print(f"Success: {summary['success'] + summary['ready_to_upload']}")
        print(f"Errors: {summary['errors']}")
        print(f"Pending: {summary['pending']}")

        if report.enabled:
            completed_skus = report.get_completed_sku_list()
            print(f"\n{'='*50}")
            print(f"Completed SKUs in Google Sheets: {len(completed_skus)}")
            print(f"{'='*50}")
            if completed_skus:
                for sku in completed_skus:
                    print(f"  ✓ {sku}")
            print(f"\n✓ Progress tracked in Google Sheets")
            print(f"  - Main sheet: All SKUs with status")
            print(f"  - Completed sheet: Ready SKUs ({len(completed_skus)})")
        else:
            print(f"\nGoogle Sheets reporting disabled")

        # Cleanup temp file if created
        if args.from_google_sheet and 'temp_input_path' in locals():
            try:
                os.unlink(temp_input_path)
                print(f"\n[INFO] Cleaned up temporary file: {temp_input_path}")
            except Exception as cleanup_error:
                print(f"[WARNING] Failed to cleanup temp file: {cleanup_error}")

    except Exception as e:
        log_event(log_file, {
            "run_id": run_id,
            "step": "pipeline_error",
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        })
        print(f"\nFatal error: {str(e)}")

        # Cleanup temp file if created
        if args.from_google_sheet and 'temp_input_path' in locals():
            try:
                os.unlink(temp_input_path)
            except Exception:
                pass

        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
