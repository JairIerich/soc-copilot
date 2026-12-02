import os
from pathlib import Path

import pytest

from soc_copilot.config import Settings
from soc_copilot.embeddings.local import LocalEmbedder


@pytest.mark.integration
def test_real_embeddings_and_token_windows():
    cache = os.environ.get("SOC_TEST_MODEL_CACHE")
    if not cache:
        pytest.skip("defina SOC_TEST_MODEL_CACHE para testar o modelo real offline")
    embedder = LocalEmbedder(
        Settings(_env_file=None, embedding_cache_dir=Path(cache), embedding_offline=True)
    )
    vectors = embedder.encode(["Falha SSH", "Falha SSH"])
    assert len(vectors[0]) == 384
    assert sum(x * y for x, y in zip(*vectors, strict=True)) == pytest.approx(1, abs=1e-5)
    text = "Falha de autenticação SSH no servidor Linux. " * 40
    pieces = embedder.split(text, 96, 16)
    assert len(pieces) > 1
    assert all(piece in text for piece in pieces)
    assert all(
        len(embedder.model.tokenizer.encode(piece)) <= embedder.model.max_seq_length
        for piece in pieces
    )
