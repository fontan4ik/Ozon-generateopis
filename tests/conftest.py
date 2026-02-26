"""Test configuration and fixtures."""

import pytest
from pathlib import Path


@pytest.fixture
def fixture_dir() -> Path:
    """Path to test fixtures directory."""
    return Path(__file__).parent / "fixtures"


@pytest.fixture
def sample_mpstats_csv(fixture_dir: Path) -> Path:
    """Path to sample MPSTATS CSV with normal data."""
    return fixture_dir / "mpstats_normal.csv"


@pytest.fixture
def sample_mpstats_csv_missing_column(fixture_dir: Path) -> Path:
    """Path to MPSTATS CSV without 'Частота WB' column."""
    return fixture_dir / "mpstats_missing_column.csv"


@pytest.fixture
def sample_mpstats_csv_empty(fixture_dir: Path) -> Path:
    """Path to empty MPSTATS CSV."""
    return fixture_dir / "mpstats_empty.csv"


@pytest.fixture
def sample_input_xlsx(fixture_dir: Path) -> Path:
    """Path to sample input Excel file."""
    return fixture_dir / "input.xlsx"
