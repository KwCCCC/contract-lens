from pathlib import Path

import chromadb
import pytest
from chromadb.api import ClientAPI

from app.chroma_init import init_collections


@pytest.fixture
def chroma_client(tmp_path: Path) -> ClientAPI:
    path = tmp_path / "chroma"
    init_collections(str(path))
    return chromadb.PersistentClient(path=str(path))
