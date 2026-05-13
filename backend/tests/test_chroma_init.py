from pathlib import Path

import chromadb
import pytest

from app.chroma_init import COLLECTION_NAMES, init_collections, verify_collections


def test_init_creates_three_collections(tmp_path: Path) -> None:
    chroma_dir = tmp_path / "chroma"
    init_collections(str(chroma_dir))

    client = chromadb.PersistentClient(path=str(chroma_dir))
    names = sorted(col.name for col in client.list_collections())
    assert names == sorted(COLLECTION_NAMES)
    assert names == ["precedents", "standards", "stats"]


def test_verify_passes_after_init(tmp_path: Path) -> None:
    chroma_dir = tmp_path / "chroma"
    init_collections(str(chroma_dir))
    verify_collections(str(chroma_dir))


def test_verify_raises_when_path_absent(tmp_path: Path) -> None:
    chroma_dir = tmp_path / "missing"
    with pytest.raises(RuntimeError, match="chroma collection missing"):
        verify_collections(str(chroma_dir))


def test_verify_raises_when_partial(tmp_path: Path) -> None:
    chroma_dir = tmp_path / "chroma"
    client = chromadb.PersistentClient(path=str(chroma_dir))
    client.get_or_create_collection(name="standards", embedding_function=None)
    client.get_or_create_collection(name="precedents", embedding_function=None)

    with pytest.raises(RuntimeError, match="stats"):
        verify_collections(str(chroma_dir))


def test_init_is_idempotent(tmp_path: Path) -> None:
    chroma_dir = tmp_path / "chroma"
    init_collections(str(chroma_dir))
    init_collections(str(chroma_dir))

    client = chromadb.PersistentClient(path=str(chroma_dir))
    names = sorted(col.name for col in client.list_collections())
    assert names == ["precedents", "standards", "stats"]
