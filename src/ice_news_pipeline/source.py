"""Source adapters for Hugging Face and offline JSONL fixtures."""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from datasets import Dataset, load_dataset

from ice_news_pipeline.constants import DATASET_ID, DEFAULT_REVISION, DEFAULT_SPLIT


@dataclass(slots=True)
class LoadedInputs:
    raw: Iterable[dict[str, Any]]
    reference: list[dict[str, Any]]
    metadata: dict[str, Any]


def _limited(dataset: Dataset, limit: int | None) -> Dataset:
    if limit is None:
        return dataset
    if limit < 1:
        raise ValueError("limit must be a positive integer")
    return dataset.select(range(min(limit, len(dataset))))


def load_huggingface_inputs(
    *,
    dataset_id: str = DATASET_ID,
    revision: str = DEFAULT_REVISION,
    split: str = DEFAULT_SPLIT,
    limit: int | None = None,
    cache_dir: Path | None = None,
) -> LoadedInputs:
    raw_dataset = load_dataset(
        dataset_id,
        "html",
        split=split,
        revision=revision,
        cache_dir=str(cache_dir) if cache_dir else None,
    )
    reference_dataset = load_dataset(
        dataset_id,
        "default",
        split=split,
        revision=revision,
        cache_dir=str(cache_dir) if cache_dir else None,
    )
    if not isinstance(raw_dataset, Dataset) or not isinstance(reference_dataset, Dataset):
        raise TypeError("Expected non-streaming Hugging Face Dataset objects")
    raw_dataset = _limited(raw_dataset, limit)
    reference_dataset = _limited(reference_dataset, limit)
    return LoadedInputs(
        raw=raw_dataset,
        reference=[dict(row) for row in reference_dataset],
        metadata={
            "source": "huggingface",
            "dataset_id": dataset_id,
            "revision": revision,
            "split": split,
            "limit": limit,
            "raw_fingerprint": getattr(raw_dataset, "_fingerprint", None),
            "reference_fingerprint": getattr(reference_dataset, "_fingerprint", None),
            "raw_rows": len(raw_dataset),
            "reference_rows": len(reference_dataset),
        },
    )


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            value = json.loads(line)
            if not isinstance(value, dict):
                raise ValueError(f"{path}:{line_number} must contain a JSON object")
            rows.append(value)
    return rows


def load_local_inputs(
    raw_jsonl: Path,
    reference_jsonl: Path,
    *,
    limit: int | None = None,
) -> LoadedInputs:
    raw = _read_jsonl(raw_jsonl)
    reference = _read_jsonl(reference_jsonl)
    if limit is not None:
        if limit < 1:
            raise ValueError("limit must be a positive integer")
        raw = raw[:limit]
        reference = reference[:limit]
    return LoadedInputs(
        raw=raw,
        reference=reference,
        metadata={
            "source": "local_jsonl",
            "raw_path": str(raw_jsonl.resolve()),
            "reference_path": str(reference_jsonl.resolve()),
            "limit": limit,
            "raw_rows": len(raw),
            "reference_rows": len(reference),
        },
    )
