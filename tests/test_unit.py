"""Test unit tests (non-browser)."""

import pandas as pd
from pathlib import Path
from src.utils import count_chars


def test_read_mpstats_csv(sample_mpstats_csv: Path):
    """Test reading MPSTATS CSV file."""
    df = pd.read_csv(sample_mpstats_csv)
    
    assert len(df) > 0
    assert "Частота WB" in df.columns
    assert "Запрос" in df.columns


def test_normalize_frequency_column():
    """Test normalizing frequency column to numeric."""
    import pandas as pd
    import numpy as np
    
    data = {
        "Запрос": ["keyword1", "keyword2", "keyword3", "keyword4"],
        "Частота WB": ["5000", "3000", "", "недоступно"]
    }
    df = pd.DataFrame(data)
    
    df["Частота WB"] = pd.to_numeric(df["Частота WB"], errors="coerce").fillna(0)
    
    assert df["Частота WB"].dtype in ["int64", "float64"]
    assert df["Частота WB"][0] == 5000
    assert df["Частота WB"][2] == 0
    assert df["Частота WB"][3] == 0


def test_filter_keywords_by_frequency(sample_mpstats_csv: Path):
    """Test filtering keywords by frequency >= 2000."""
    df = pd.read_csv(sample_mpstats_csv)
    df["Частота WB"] = pd.to_numeric(df["Частота WB"], errors="coerce").fillna(0)
    
    filtered = df[df["Частота WB"] >= 2000]
    
    assert len(filtered) < len(df)
    assert all(freq >= 2000 for freq in filtered["Частота WB"])


def test_deduplicate_keywords():
    """Test deduplicating exact keyword matches."""
    keywords = [
        "беспроводная мышь",
        "компьютерная мышь",
        "беспроводная мышь",
        "игровая мышь",
        "компьютерная мышь"
    ]
    
    unique_keywords = list(dict.fromkeys(keywords))
    
    assert len(unique_keywords) == 3
    assert unique_keywords == ["беспроводная мышь", "компьютерная мышь", "игровая мышь"]


def test_description_length_validation():
    """Test description length validation (1000-2000 chars)."""
    valid_description = "A" * 1500
    short_description = "B" * 500
    long_description = "C" * 2500
    
    MIN_LENGTH = 1000
    MAX_LENGTH = 2000
    
    assert MIN_LENGTH <= len(valid_description) <= MAX_LENGTH
    assert len(short_description) < MIN_LENGTH
    assert len(long_description) > MAX_LENGTH


def test_count_chars_with_and_without_spaces():
    """Test character counting with/without spaces."""
    text = "  Hello World  "

    with_spaces = count_chars(text, without_spaces=False)
    without_spaces = count_chars(text, without_spaces=True)

    assert with_spaces == 15
    assert without_spaces == 10
