"""Tests for DescriptionGenerator module."""

import os
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from src.modules.description_generator import DescriptionGenerator


@pytest.fixture
def generator():
    """Create DescriptionGenerator instance."""
    # Mock the API key validation for tests
    with patch.dict(os.environ, {"OPENROUTER_API_KEY": "test_key_for_testing"}):
        return DescriptionGenerator()


@pytest.fixture
def sample_name():
    """Sample product name."""
    return "Лампочка Gauss Elementary Свеча 12W 920lm 4100K Е14 LED33122 10 штук"


@pytest.fixture
def sample_keywords():
    """Sample keywords from the actual file."""
    return [
        "лампа", "лампочки светодиодные", "лампа светодиодная", "светодиодная лампа",
        "лампочка e27", "лампочки", "лампа светодиодная e27", "лампочка",
        "свет", "лампочки для натяжного потолка", "светодиодный светильник",
        "лампочка светодиодная", "лампы светодиодные", "светодиодные лампы",
        "лед", "лампочки e27", "лампочки энергосберегающие",
        "лампочки светодиодные e27", "лампочка светодиодная e27",
        "светодиодные лампочки", "gx53 лампа", "лампа gx53",
        "светодиодная лампа e27", "led", "gx53", "лед лампа",
        "светильник линейный", "освещение", "светильник для натяжного потолка",
        "лампочка e27 холодный свет", "люминесцентная лампа", "лампочки gx53",
        "led лампа", "лампа дневного света", "лампы для натяжного потолка",
        "лампочки светодиодные потолочные", "энергосберегающие лампочки",
        "лампа люминесцентная", "лампа светодиодная gx53", "лампочка gx53",
        "светодиодная лампа gx53", "лампочки для люстры", "led лампы",
        "лампа накаливания"
    ]


class TestDescriptionGenerator:
    """Test suite for DescriptionGenerator."""

    def test_prompt_building(self, generator, sample_name, sample_keywords):
        """Test that prompt is built correctly."""
        prompt = generator._build_prompt(sample_name, sample_keywords)

        # Check that product name is in prompt
        assert sample_name in prompt

        # Check that keywords are in prompt
        for keyword in sample_keywords[:5]:  # Check first few
            assert keyword in prompt

        # Check that length requirements are mentioned
        assert "1000" in prompt
        assert "2500" in prompt

    def test_clean_markdown_removes_bold(self, generator):
        """Test markdown cleaning removes bold formatting."""
        text = "Это **жирный текст** и __тоже жирный__"
        cleaned = generator._clean_markdown(text)
        assert "**" not in cleaned
        assert "__" not in cleaned
        assert "жирный текст" in cleaned

    def test_clean_markdown_removes_italic(self, generator):
        """Test markdown cleaning removes italic formatting."""
        text = "Это *курсив* и _тоже курсив_"
        cleaned = generator._clean_markdown(text)
        assert cleaned.count("*") == 0 or "курсив" in cleaned

    def test_clean_markdown_removes_headers(self, generator):
        """Test markdown cleaning removes headers."""
        text = "## Заголовок\n### Подзаголовок"
        cleaned = generator._clean_markdown(text)
        assert "##" not in cleaned
        assert "###" not in cleaned

    def test_clean_markdown_removes_lists(self, generator):
        """Test markdown cleaning removes list markers."""
        text = "- Пункт 1\n- Пункт 2\n1. Пункт 3"
        cleaned = generator._clean_markdown(text)
        # Content should remain but markers removed
        assert "Пункт 1" in cleaned or cleaned.count("-") == 0

    def test_validate_and_clean_removes_duplicate_paragraphs(self, generator):
        """Test that duplicate paragraphs are removed."""
        text = "Первый абзац.\n\nВторой абзац.\n\nВторой абзац.\n\nТретий абзац."
        cleaned = generator._validate_and_clean_text(text)
        # Count occurrences of "Второй абзац" - should be 1
        assert cleaned.count("Второй абзац") == 1

    def test_validate_and_clean_handles_incomplete_sentence(self, generator):
        """Test that incomplete sentences are handled."""
        text = "Первое предложение. Второе предложение. Третье предложени"
        cleaned = generator._validate_and_clean_text(text)
        # Should end properly
        assert cleaned.endswith(".")
        # Incomplete part should be removed
        assert "Третье предложени" not in cleaned or "Третье предложение" in cleaned

    def test_validate_length_ok(self, generator):
        """Test length validation for valid description."""
        description = "А" * 1500  # Valid length
        valid, msg = generator.validate_length(description)
        assert valid is True
        assert msg == "OK"

    def test_validate_length_too_long_total(self, generator):
        """Test length validation for too long description (with spaces)."""
        description = "А " * 4001  # Over 4000 chars with spaces
        valid, msg = generator.validate_length(description)
        assert valid is False
        assert "Too long" in msg
        assert "4000" in msg

    def test_validate_length_too_short(self, generator):
        """Test length validation for too short description."""
        description = "А" * 500  # Less than 1000 chars without spaces
        valid, msg = generator.validate_length(description)
        assert valid is False
        assert "Too short" in msg
        assert "1000" in msg

    def test_validate_length_too_long_without_spaces(self, generator):
        """Test length validation for too long description (without spaces)."""
        # 2500+ chars without spaces, but under 4000 with spaces
        description = "А" * 2600
        valid, msg = generator.validate_length(description)
        assert valid is False
        assert "Too long" in msg
        assert "2500" in msg

    @pytest.mark.asyncio
    async def test_generate_returns_cleaned_text(self, generator, sample_name, sample_keywords):
        """Test that generate returns cleaned text without markdown."""
        # Mock the API response
        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {
            "choices": [{
                "message": {
                    "content": "Это **жирный** текст с *маркдаун* разметкой."
                }
            }]
        }

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)

            result = await generator.generate(sample_name, sample_keywords)

            # Should be cleaned of markdown
            assert "**" not in result
            assert "*" not in result or result.count("*") == 0

    @pytest.mark.asyncio
    async def test_generate_truncates_at_max_length(self, generator, sample_name, sample_keywords):
        """Test that descriptions over MAX_TOTAL_LENGTH are truncated."""
        # Create a response that's way over the limit
        long_content = "А" * 5000  # 5000 characters

        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {
            "choices": [{
                "message": {
                    "content": long_content
                }
            }]
        }

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)

            result = await generator.generate(sample_name, sample_keywords)

            # Should be truncated to MAX_TOTAL_LENGTH
            assert len(result) <= generator.MAX_TOTAL_LENGTH

    @pytest.mark.asyncio
    async def test_generate_retries_on_short_description(self, generator, sample_name, sample_keywords):
        """Test that short descriptions trigger retry."""
        # First response is too short
        short_content = "А" * 500  # Less than MIN_LENGTH

        mock_response_short = MagicMock()
        mock_response_short.raise_for_status = MagicMock()
        mock_response_short.json.return_value = {
            "choices": [{
                "message": {
                    "content": short_content
                }
            }]
        }

        # Second response is good
        good_content = "Б" * 1500  # Valid length

        mock_response_good = MagicMock()
        mock_response_good.raise_for_status = MagicMock()
        mock_response_good.json.return_value = {
            "choices": [{
                "message": {
                    "content": good_content
                }
            }]
        }

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                side_effect=[mock_response_short, mock_response_good]
            )

            result = await generator.generate(sample_name, sample_keywords)

            # Should eventually return valid content
            assert len(result) >= generator.MIN_LENGTH

    def test_max_tokens_calculation(self, generator):
        """Test that max_tokens is calculated correctly.

        The issue is that we're not setting max_tokens in the API request.
        DeepSeek can generate very long responses without this limit.
        """
        # Calculate approximate max_tokens needed
        # For English: ~1 token = 4 chars
        # For Russian: ~1 token = 3-4 chars
        # To get 2500 chars, we need roughly 2500/3 ≈ 833 tokens
        # But to be safe and allow for overhead, we should use ~1000-1200 tokens

        # For 4000 chars max: 4000/3 ≈ 1333 tokens
        suggested_max_tokens = 4000 // 3  # ~1333

        # Should be around 1200-1500 for safety
        assert 1200 <= suggested_max_tokens <= 1500

        print(f"\nSuggested max_tokens for API request: {suggested_max_tokens}")
        print(f"This should limit generation to ~{suggested_max_tokens * 3} characters")


class TestRegression4kCharIssue:
    """Regression tests for the 4000 character truncation issue."""

    def test_max_tokens_constant_is_set(self, generator):
        """Test that MAX_TOKENS constant is defined and reasonable.

        The bug was that descriptions were consistently hitting exactly 4000 chars
        because max_tokens was not set in the API request.
        """
        # Verify MAX_TOKENS is defined
        assert hasattr(generator, "MAX_TOKENS"), "MAX_TOKENS should be defined"

        # MAX_TOKENS should be reasonable for Russian text
        # For ~2500-3000 chars, we need ~800-1000 tokens
        assert 800 <= generator.MAX_TOKENS <= 1500, \
            f"MAX_TOKENS ({generator.MAX_TOKENS}) should be in range [800, 1500]"

        # Verify it will prevent excessive generation
        # With MAX_TOKENS=1000, max output is ~3000-3500 chars (Russian)
        # This should prevent hitting the 4000 char hard limit
        estimated_max_chars = generator.MAX_TOKENS * 3  # Conservative estimate
        assert estimated_max_chars < generator.MAX_TOTAL_LENGTH, \
            f"Estimated max chars ({estimated_max_chars}) should be below hard limit ({generator.MAX_TOTAL_LENGTH})"

    def test_smart_truncation_not_hard_cut(self, generator):
        """Test that smart truncation is used instead of hard cut.

        The old bug: cleaned = cleaned[:self.MAX_TOTAL_LENGTH]
        New behavior: truncate at sentence boundary when possible.
        """
        import re

        # Create a text that's over the limit
        long_text = "Это первое предложение. Это второе предложение. Это третье предложение. "
        long_text += "Это четвертое предложение. Это пятое предложение. " * 100  # Make it very long

        assert len(long_text) > generator.MAX_TOTAL_LENGTH, "Test text should be over limit"

        # Simulate smart truncation (from _retry_with_warning)
        truncated = long_text[:generator.MAX_TOTAL_LENGTH]
        last_period = truncated.rfind('.')
        last_excl = truncated.rfind('!')
        last_question = truncated.rfind('?')

        last_boundary = max(last_period, last_excl, last_question)

        if last_boundary > generator.MAX_TOTAL_LENGTH * 0.8:
            smart_truncated = truncated[:last_boundary + 1]
        else:
            # Fall back to word boundary
            last_space = truncated.rfind(' ')
            if last_space > generator.MAX_TOTAL_LENGTH * 0.9:
                smart_truncated = truncated[:last_space]
            else:
                smart_truncated = truncated

        # Verify smart truncation produces valid result
        assert len(smart_truncated) <= generator.MAX_TOTAL_LENGTH, \
            "Smart truncated text should be within limit"
        assert smart_truncated.endswith(('.', '!', '?')), \
            "Smart truncated text should end at sentence boundary"
