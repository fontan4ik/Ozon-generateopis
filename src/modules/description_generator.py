"""SEO description generation via OpenRouter API."""

import os
from pathlib import Path
from typing import List

from src.exceptions import PipelineStepError


class DescriptionGenerator:
    """Generates SEO descriptions using OpenRouter AI."""

    API_URL = "https://openrouter.ai/api/v1/chat/completions"
    MODEL = "stepfun/step-3.5-flash:free"  # Use stable DeepSeek Chat model
    MIN_LENGTH = 1000  # Characters without spaces (soft limit for AI)
    MAX_LENGTH = 2500  # Characters without spaces (soft limit for AI)
    MAX_TOTAL_LENGTH = 4000  # Total characters WITH spaces (hard limit)
    MAX_RETRIES = 3

    # Token limit for API requests
    # For Russian text: ~1 token ≈ 3-4 characters
    # To get ~2500 chars, we need ~700-850 tokens
    # Set to 1000 to be safe (allows ~3000-3500 chars)
    MAX_TOKENS = 1000

    def __init__(self):
        """Initialize generator with API key."""
        self.api_key = os.getenv("OPENROUTER_API_KEY")

        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY must be set in .env")

        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/anthropics/claude-code",  # App URL for attribution
            "X-Title": "Ozon SEO Pipeline"  # App name for rankings
        }

    def _build_prompt(self, name: str, keywords: List[str]) -> str:
        """Build prompt from product name and keywords."""
        keywords_str = ", ".join(str(k) for k in keywords)

        prompt = f"""Ты опытный SEO-специалист. Сгенерируй SEO‑описание товара: "{name}".

Требования: Используй максимальное количество ключевых слов из списка, без перечисления и без переспама; заспамленность текста < 50%. Объём: {self.MIN_LENGTH}-{self.MAX_LENGTH} знаков с пробелами. Стиль: продающий, информативный, без клише («лучший», «топ», «номер один») и без капса. Обязательно упомяни характеристики товара. Не добавляй того, чего нет в названии (диммирование, самоклейка, влагозащита и т.д.), если это не указано в ключах.

ВАЖНО: Не используй Markdown-форматирование. Не используй символы **жирный**, *курсив*, ##заголовки, -списки и другие markdown-разметки. Используй только обычный текст с кириллицей и латиницей, цифры, знаки препинания.

КРИТИЧЕСКИ ВАЖНО: Генерируй УНИКАЛЬНЫЙ текст без повторений. Не повторяй одинаковые фразы или предложения. Каждое предложение должно быть уникальным и нести новую информацию.

Ключевые слова: ({keywords_str})."""
        return prompt

    def _validate_and_clean_text(self, text: str) -> str:
        """Validate and clean generated text.

        Checks:
        1. Remove duplicate paragraphs
        2. Check if text ends properly (not mid-sentence)
        3. Clean up any trailing garbage
        """
        import re

        # Split into paragraphs
        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]

        # Remove duplicate consecutive paragraphs
        cleaned_paragraphs = []
        prev_paragraph = None

        for para in paragraphs:
            # Skip if identical to previous paragraph
            if para == prev_paragraph:
                continue
            cleaned_paragraphs.append(para)
            prev_paragraph = para

        # Rejoin text
        text = '\n\n'.join(cleaned_paragraphs)

        # Check if text ends mid-sentence (no proper ending)
        # Proper endings: . ! ? ...) or ellipsis ...
        if text and not re.search(r'[.!?…]\s*$', text.strip()):
            # Text ends mid-sentence, try to find last complete sentence
            # Look for the last sentence ending
            sentences = re.split(r'(?<=[.!?…])\s+', text)
            if len(sentences) > 1:
                # Take all but the incomplete last sentence
                text = '. '.join(sentences[:-1])
                if text and not text.endswith('.'):
                    text += '.'
            else:
                # Only one sentence and it's incomplete - this is bad
                # Try to at least end it gracefully
                text = text.rstrip()
                if not text.endswith('.'):
                    text += '.'

        # Final cleanup
        text = text.strip()

        # Remove any trailing incomplete words/fragments
        text = re.sub(r'\s+[^\s]*$', '', text)

        # Ensure text ends with proper punctuation
        if text and not text[-1] in '.!?…':
            text += '.'

        return text

    def _clean_markdown(self, text: str) -> str:
        """Remove markdown formatting from text.

        Removes common markdown patterns:
        - **bold** and __text__
        - *italic* and _text_
        - ## headers
        - - lists and bullet points
        - [links](url)
        - `code`
        """
        import re

        # Remove bold **text** and __text__
        text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
        text = re.sub(r'__([^_]+)__', r'\1', text)

        # Remove italic *text* and _text_ (but not within words)
        text = re.sub(r'(?<!\w)\*([^*]+)\*(?!\w)', r'\1', text)
        text = re.sub(r'(?<!\w)_([^_]+)_(?!\w)', r'\1', text)

        # Remove headers ##, ###, etc.
        text = re.sub(r'^#+\s*', '', text, flags=re.MULTILINE)

        # Remove markdown list items but keep the content
        text = re.sub(r'^[\s]*[-*+]\s+', '', text, flags=re.MULTILINE)
        text = re.sub(r'^[\s]*\d+\.\s+', '', text, flags=re.MULTILINE)

        # Remove markdown links [text](url) -> text
        text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)

        # Remove inline `code`
        text = re.sub(r'`([^`]+)`', r'\1', text)

        # Remove horizontal rules
        text = re.sub(r'^[\s]*[-*_]{3,}[\s]*$', '', text, flags=re.MULTILINE)

        # Clean up excessive whitespace
        text = re.sub(r'\n{3,}', '\n\n', text)  # Max 2 consecutive newlines
        text = text.strip()

        return text

    async def generate(self, name: str, keywords: List[str]) -> str:
        """Generate description using OpenRouter API."""
        prompt = self._build_prompt(name, keywords)

        for attempt in range(self.MAX_RETRIES):
            try:
                import httpx

                async with httpx.AsyncClient(timeout=60.0) as client:
                    response = await client.post(
                        self.API_URL,
                        headers=self.headers,
                        json={
                            "model": self.MODEL,
                            "messages": [
                                {
                                    "role": "user",
                                    "content": prompt
                                }
                            ],
                            "temperature": 0.7,
                            "max_tokens": self.MAX_TOKENS  # Prevent excessive generation
                        }
                    )
                    response.raise_for_status()

                    data = response.json()
                    content = data["choices"][0]["message"]["content"]

                    # Check soft limits (without spaces) - for AI prompt guidance
                    content_no_spaces = content.strip().replace(" ", "")
                    if not content or len(content_no_spaces) < self.MIN_LENGTH:
                        return await self._retry_with_warning(prompt, "Description too short")

                    if len(content_no_spaces) > self.MAX_LENGTH:
                        return await self._retry_with_warning(prompt, "Description too long")

                    # Clean markdown formatting from generated content
                    cleaned_content = self._clean_markdown(content.strip())

                    # Validate and clean: remove duplicates, check for incomplete sentences
                    cleaned_content = self._validate_and_clean_text(cleaned_content)

                    # Hard limit: total characters WITH spaces must not exceed MAX_TOTAL_LENGTH
                    if len(cleaned_content) > self.MAX_TOTAL_LENGTH:
                        return await self._retry_with_warning(
                            prompt,
                            f"Description too long (>{self.MAX_TOTAL_LENGTH} total characters with spaces)"
                        )

                    return cleaned_content

            except Exception as e:
                if attempt == self.MAX_RETRIES - 1:
                    raise PipelineStepError(
                        "description_generation_fail",
                        f"Failed to generate description after {self.MAX_RETRIES} attempts: {str(e)}",
                        {"product_name": name, "keywords_count": len(keywords)}
                    )
                continue

        raise PipelineStepError(
            "description_generation_fail",
            f"Failed to generate description after {self.MAX_RETRIES} attempts",
            {"product_name": name, "keywords_count": len(keywords)}
        )

    async def _retry_with_warning(self, prompt: str, warning: str) -> str:
        """Retry generation with same prompt but lower temperature.

        Note: We don't add warning to prompt to avoid confusing the model.
        The warning parameter is only for logging/debugging purposes.
        """
        import httpx
        import re

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                self.API_URL,
                headers=self.headers,
                json={
                    "model": self.MODEL,
                    "messages": [
                        {
                            "role": "user",
                            "content": prompt  # Use same prompt, no warning added
                        }
                    ],
                    "temperature": 0.3,  # Lower temperature for more focused output
                    "max_tokens": self.MAX_TOKENS  # Prevent excessive generation
                }
            )
            response.raise_for_status()

            data = response.json()
            content = data["choices"][0]["message"]["content"].strip()
            # Clean markdown formatting from retried content
            cleaned = self._clean_markdown(content)
            # Validate and clean: remove duplicates, check for incomplete sentences
            cleaned = self._validate_and_clean_text(cleaned)

            # Smart truncation as last resort: find last complete sentence within limit
            if len(cleaned) > self.MAX_TOTAL_LENGTH:
                # Instead of hard cut at 4000, find the last sentence boundary
                truncated = cleaned[:self.MAX_TOTAL_LENGTH]

                # Find the last sentence ending (. ! ?) in the truncated text
                last_period = truncated.rfind('.')
                last_excl = truncated.rfind('!')
                last_question = truncated.rfind('?')
                last_ellipsis = truncated.rfind('…')

                # Use the latest sentence ending
                last_boundary = max(last_period, last_excl, last_question, last_ellipsis)

                if last_boundary > self.MAX_TOTAL_LENGTH * 0.8:  # At least 80% of limit
                    # Truncate at sentence boundary
                    cleaned = truncated[:last_boundary + 1]
                else:
                    # No good sentence boundary found, use hard limit but try to end at word boundary
                    # Find last space before the limit
                    last_space = truncated.rfind(' ')
                    if last_space > self.MAX_TOTAL_LENGTH * 0.9:  # At least 90% of limit
                        cleaned = truncated[:last_space]
                    else:
                        cleaned = truncated

            return cleaned

    def validate_length(self, description: str) -> tuple[bool, str]:
        """Validate description length meets requirements.

        Checks:
        1. Hard limit: total characters WITH spaces <= MAX_TOTAL_LENGTH (4000)
        2. Soft limits (without spaces): MIN_LENGTH <= length <= MAX_LENGTH
        """
        # Hard limit: total characters WITH spaces
        total_length = len(description)
        if total_length > self.MAX_TOTAL_LENGTH:
            return False, f"Too long ({total_length} > {self.MAX_TOTAL_LENGTH} total characters with spaces)"

        # Soft limits: characters WITHOUT spaces (for AI prompt guidance)
        length_no_spaces = len(description.replace(" ", ""))
        if length_no_spaces < self.MIN_LENGTH:
            return False, f"Too short ({length_no_spaces} < {self.MIN_LENGTH} characters without spaces)"

        if length_no_spaces > self.MAX_LENGTH:
            return False, f"Too long ({length_no_spaces} > {self.MAX_LENGTH} characters without spaces)"

        return True, "OK"

    def save_description(self, output_path: Path, description: str) -> None:
        """Save generated description to file."""
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(description)
