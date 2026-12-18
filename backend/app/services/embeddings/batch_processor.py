"""Batch iterator for memory-bounded local embedding generation."""

from collections.abc import Iterator, Sequence
from typing import TypeVar

T = TypeVar("T")


def iter_batches(items: Sequence[T], batch_size: int) -> Iterator[Sequence[T]]:
    """Yield slices of size <= batch_size."""
    step = max(1, batch_size)
    for start in range(0, len(items), step):
        yield items[start : start + step]
