"""Deterministic normalization helpers.

Raw values are never silently discarded in the source data. These helpers only normalize the
derived analytical representation and explicitly recognize the source's ``"not found"``
sentinel.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from datetime import date, datetime
from typing import Any
from urllib.parse import urlsplit, urlunsplit

from ice_news_pipeline.constants import MISSING_SENTINELS

_SPACE_RE = re.compile(r"[^\S\n]+")
_MULTI_NEWLINE_RE = re.compile(r"\n{2,}")
_TOKEN_RE = re.compile(r"\b[\w’'-]+\b", re.UNICODE)

DATE_FORMATS = (
    "%m/%d/%Y",
    "%B %d, %Y",
    "%b %d, %Y",
    "%Y-%m-%d",
)


def is_missing(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip().casefold() in MISSING_SENTINELS
    return False


def normalize_text(value: Any, *, preserve_lines: bool = False) -> str | None:
    if is_missing(value):
        return None
    text = unicodedata.normalize("NFC", str(value)).replace("\xa0", " ")
    if preserve_lines:
        lines = [_SPACE_RE.sub(" ", line).strip() for line in text.splitlines()]
        normalized = "\n".join(line for line in lines if line)
        return _MULTI_NEWLINE_RE.sub("\n", normalized) or None
    normalized = _SPACE_RE.sub(" ", text.replace("\n", " ")).strip()
    return normalized or None


def normalize_url(value: Any) -> str | None:
    text = normalize_text(value)
    if text is None:
        return None
    parts = urlsplit(text)
    if not parts.scheme or not parts.netloc:
        return text.rstrip("/")
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((parts.scheme.casefold(), parts.netloc.casefold(), path, parts.query, ""))


def parse_date(value: Any) -> date | None:
    text = normalize_text(value)
    if text is None:
        return None
    iso_candidate = text.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(iso_candidate).date()
    except ValueError:
        pass
    for date_format in DATE_FORMATS:
        try:
            return datetime.strptime(text, date_format).date()
        except ValueError:
            continue
    return None


def iso_date(value: Any) -> str | None:
    parsed = parse_date(value)
    return parsed.isoformat() if parsed else None


def normalize_for_match(value: Any) -> str | None:
    text = normalize_text(value, preserve_lines=False)
    return text.casefold() if text else None


def tokens(value: Any) -> list[str]:
    text = normalize_for_match(value)
    return _TOKEN_RE.findall(text) if text else []


def token_f1(left: Any, right: Any) -> float:
    left_tokens = Counter(tokens(left))
    right_tokens = Counter(tokens(right))
    if not left_tokens and not right_tokens:
        return 1.0
    if not left_tokens or not right_tokens:
        return 0.0
    overlap = sum((left_tokens & right_tokens).values())
    precision = overlap / sum(left_tokens.values())
    recall = overlap / sum(right_tokens.values())
    return 2 * precision * recall / (precision + recall) if precision + recall else 0.0
