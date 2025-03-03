"""JSON file-based storage backend."""

import json
import os

from .exceptions import StorageError


class Storage:
    """Persistent JSON file storage for collections."""

    def __init__(self, base_path: str) -> None:
        self.base_path = base_path
        os.makedirs(self.base_path, exist_ok=True)

    def _file_path(self, collection: str) -> str:
        safe_name = collection.replace("/", "_").replace("\\", "_")
        return os.path.join(self.base_path, f"{safe_name}.json")

    def load(self, collection: str) -> list:
        path = self._file_path(collection)
        if not os.path.exists(path):
            return []
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, list):
                raise StorageError(f"Collection {collection} is not a list")
            return data
        except json.JSONDecodeError as exc:
            raise StorageError(
                f"Corrupt data in collection {collection}"
            ) from exc

    def save(self, collection: str, data: list) -> None:
        if not isinstance(data, list):
            raise StorageError("Data must be a list")
        path = self._file_path(collection)
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, default=str)
        except OSError as exc:
            raise StorageError(
                f"Failed to write collection {collection}"
            ) from exc

    def exists(self, collection: str) -> bool:
        return os.path.exists(self._file_path(collection))

    def delete_collection(self, collection: str) -> bool:
        path = self._file_path(collection)
        if os.path.exists(path):
            os.remove(path)
            return True
        return False

    def list_collections(self) -> list[str]:
        result: list[str] = []
        if not os.path.isdir(self.base_path):
            return result
        for fname in os.listdir(self.base_path):
            if fname.endswith(".json"):
                result.append(fname[:-5])
        return result

