from __future__ import annotations

import math
import re


class FixedSizeChunker:
    """
    Split text into fixed-size chunks with optional overlap.

    Rules:
        - Each chunk is at most chunk_size characters long.
        - Consecutive chunks share overlap characters.
        - The last chunk contains whatever remains.
        - If text is shorter than chunk_size, return [text].
    """

    def __init__(self, chunk_size: int = 500, overlap: int = 50) -> None:
        self.chunk_size = chunk_size
        self.overlap = overlap

    def chunk(self, text: str) -> list[str]:
        if not text:
            return []
        if len(text) <= self.chunk_size:
            return [text]

        step = self.chunk_size - self.overlap
        chunks: list[str] = []
        for start in range(0, len(text), step):
            chunk = text[start : start + self.chunk_size]
            chunks.append(chunk)
            if start + self.chunk_size >= len(text):
                break
        return chunks


class SentenceChunker:
    """
    Split text into chunks of at most max_sentences_per_chunk sentences.

    Sentence detection: split on ". ", "! ", "? " or ".\n".
    Strip extra whitespace from each chunk.
    """

    def __init__(self, max_sentences_per_chunk: int = 3) -> None:
        self.max_sentences_per_chunk = max(1, max_sentences_per_chunk)

    def chunk(self, text: str) -> list[str]:
        if not text:
            return []
        
        # Split on ". ", "! ", "? " or ".\n"
        # We use a non-capturing group to keep the punctuation
        sentences = re.split(r'(?<=[.!?])\s+', text.strip())
        
        chunks = []
        for i in range(0, len(sentences), self.max_sentences_per_chunk):
            chunk_sentences = sentences[i : i + self.max_sentences_per_chunk]
            chunk_text = " ".join(s.strip() for s in chunk_sentences if s.strip())
            if chunk_text:
                chunks.append(chunk_text)
        return chunks


class RecursiveChunker:
    """
    Recursively split text using separators in priority order.

    Default separator priority:
        ["\n\n", "\n", ". ", " ", ""]
    """

    DEFAULT_SEPARATORS = ["\n\n", "\n", ". ", " ", ""]

    def __init__(self, separators: list[str] | None = None, chunk_size: int = 500) -> None:
        self.separators = self.DEFAULT_SEPARATORS if separators is None else list(separators)
        self.chunk_size = chunk_size

    def chunk(self, text: str) -> list[str]:
        if not text:
            return []
        return self._split(text, self.separators)

    def _split(self, text: str, separators: list[str]) -> list[str]:
        if len(text) <= self.chunk_size:
            return [text.strip()] if text.strip() else []

        if not separators:
            # No more separators, return the long text as is or split by size
            return [text[i : i + self.chunk_size].strip() for i in range(0, len(text), self.chunk_size) if text[i : i + self.chunk_size].strip()]

        separator = separators[0]
        remaining_separators = separators[1:]

        # Split by the current separator
        if separator == "":
            # Character-wise split if empty string separator
            parts = [c for c in text]
        else:
            parts = text.split(separator)

        final_chunks = []
        current_chunk_parts = []
        current_len = 0

        for i, part in enumerate(parts):
            # If a single part is still too long, recurse on it
            if len(part) > self.chunk_size:
                # Flush current buffer first
                if current_chunk_parts:
                    final_chunks.append(separator.join(current_chunk_parts).strip())
                    current_chunk_parts = []
                    current_len = 0
                
                # Recurse
                sub_chunks = self._split(part, remaining_separators)
                final_chunks.extend(sub_chunks)
            else:
                # Try to add to current chunk
                # Account for separator length in the calculation
                sep_len = len(separator) if current_chunk_parts else 0
                if current_len + sep_len + len(part) <= self.chunk_size:
                    current_chunk_parts.append(part)
                    current_len += sep_len + len(part)
                else:
                    # Flush and start new
                    if current_chunk_parts:
                        final_chunks.append(separator.join(current_chunk_parts).strip())
                    current_chunk_parts = [part]
                    current_len = len(part)

        # Final flush
        if current_chunk_parts:
            final_chunks.append(separator.join(current_chunk_parts).strip())

        return [c for c in final_chunks if c]


def _dot(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def compute_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """
    Compute cosine similarity between two vectors.

    cosine_similarity = dot(a, b) / (||a|| * ||b||)

    Returns 0.0 if either vector has zero magnitude.
    """
    if not vec_a or not vec_b:
        return 0.0
    
    dot_prod = _dot(vec_a, vec_b)
    mag_a = math.sqrt(_dot(vec_a, vec_a))
    mag_b = math.sqrt(_dot(vec_b, vec_b))
    
    if mag_a == 0 or mag_b == 0:
        return 0.0
    
    return dot_prod / (mag_a * mag_b)


class ChunkingStrategyComparator:
    """Run all built-in chunking strategies and compare their results."""

    def compare(self, text: str, chunk_size: int = 200) -> dict:
        fixed = FixedSizeChunker(chunk_size=chunk_size, overlap=20)
        sentence = SentenceChunker(max_sentences_per_chunk=3)
        recursive = RecursiveChunker(chunk_size=chunk_size)

        results = {
            "fixed_size": fixed.chunk(text),
            "by_sentences": sentence.chunk(text),
            "recursive": recursive.chunk(text),
        }

        comparison = {}
        for key, chunks in results.items():
            avg_len = sum(len(c) for c in chunks) / len(chunks) if chunks else 0
            comparison[key] = {
                "count": len(chunks),
                "avg_length": round(avg_len, 1),
                "chunks": chunks,
            }
        return comparison
