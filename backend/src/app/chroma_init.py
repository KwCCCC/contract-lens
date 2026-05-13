from pathlib import Path

import chromadb

COLLECTION_NAMES: tuple[str, ...] = ("standards", "precedents", "stats")


def init_collections(path: str) -> None:
    Path(path).mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=path)
    for name in COLLECTION_NAMES:
        client.get_or_create_collection(name=name, embedding_function=None)


def verify_collections(path: str) -> None:
    if not Path(path).exists():
        raise RuntimeError(
            f"chroma collection missing: store path absent ({path})"
        )
    client = chromadb.PersistentClient(path=path)
    existing = {col.name for col in client.list_collections()}
    missing = [name for name in COLLECTION_NAMES if name not in existing]
    if missing:
        raise RuntimeError(f"chroma collection missing: {', '.join(missing)}")
