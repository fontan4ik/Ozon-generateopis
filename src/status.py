"""Status constants for pipeline steps."""

STATUS_OK = "OK"
STATUS_OK_READY_TO_UPLOAD = "OK_READY_TO_UPLOAD"

STATUS_OZON_NO_RESULTS = "OZON_NO_RESULTS"
STATUS_OZON_SELLER_NOT_FOUND = "OZON_SELLER_NOT_FOUND"
STATUS_OZON_SKU_NOT_FOUND = "OZON_SKU_NOT_FOUND"
STATUS_NOT_ENOUGH_COMPETITORS = "NOT_ENOUGH_COMPETITORS"

STATUS_MPSTATS_NOT_LOGGED_IN = "MPSTATS_NOT_LOGGED_IN"
STATUS_MPSTATS_CSV_READ_FAIL = "MPSTATS_CSV_READ_FAIL"
STATUS_MPSTATS_BAD_FORMAT = "MPSTATS_BAD_FORMAT"

STATUS_NO_KEYWORDS = "NO_KEYWORDS"
STATUS_KEYWORDS_TOO_FEW = "KEYWORDS_TOO_FEW"

STATUS_DESCRIPTION_LENGTH_FAIL = "DESCRIPTION_LENGTH_FAIL"
STATUS_DESCRIPTION_POLICY_FAIL = "DESCRIPTION_POLICY_FAIL"
STATUS_OPENROUTER_ERROR = "OPENROUTER_ERROR"

STATUS_OZON_ID_RESOLVE_FAIL = "OZON_ID_RESOLVE_FAIL"
STATUS_OZON_API_ERROR = "OZON_API_ERROR"

STATUS_VALIDATION_ERROR = "VALIDATION_ERROR"
STATUS_INPUT_ERROR = "INPUT_ERROR"
STATUS_BROWSER_ERROR = "BROWSER_ERROR"
STATUS_UNKNOWN_ERROR = "UNKNOWN_ERROR"


PIPELINE_STEPS = {
    "validation": "Validation",
    "browser_connect": "Browser Connect",
    "ozon_search": "Ozon Search",
    "ozon_parse_competitors": "Ozon Parse Competitors",
    "mpstats_navigate": "MPSTATS Navigate",
    "mpstats_build_query": "MPSTATS Build Query",
    "mpstats_download": "MPSTATS Download",
    "filter_keywords": "Filter Keywords",
    "generate_description": "Generate Description",
    "ozon_resolve_id": "Ozon Resolve ID",
    "ozon_update": "Ozon Update",
}


def is_success_status(status: str) -> bool:
    """Check if status indicates success."""
    return status in (STATUS_OK, STATUS_OK_READY_TO_UPLOAD)


def is_retryable_status(status: str) -> bool:
    """Check if error is retryable (temporary)."""
    retryable = [
        STATUS_OZON_NO_RESULTS,
        STATUS_MPSTATS_NOT_LOGGED_IN,
        STATUS_OPENROUTER_ERROR,
        STATUS_OZON_API_ERROR,
        STATUS_BROWSER_ERROR,
    ]
    return status in retryable


def is_fatal_status(status: str) -> bool:
    """Check if error is fatal (no retry)."""
    return not is_success_status(status) and not is_retryable_status(status)
