import hashlib
import math
from pathlib import Path

import pytest

from soc_copilot.config import Settings


class FakeEmbedder:
    """Somente testes unitários; nunca selecionado pela aplicação."""

    identity = "test-hash-v1"

    def encode(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for text in texts:
            vector = [0.0] * 32
            for word in text.lower().split():
                vector[hashlib.sha256(word.encode()).digest()[0] % 32] += 1
            norm = math.sqrt(sum(x * x for x in vector)) or 1
            vectors.append([x / norm for x in vector])
        return vectors

    def split(self, text: str, size: int, overlap: int) -> list[str]:
        words = text.split()
        return [" ".join(words[i : i + size]) for i in range(0, len(words), size - overlap)]


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    root = tmp_path / "data"
    root.mkdir()
    return Settings(_env_file=None, data_dir=root, chroma_dir=tmp_path / "chroma")


@pytest.fixture
def embedder() -> FakeEmbedder:
    return FakeEmbedder()
