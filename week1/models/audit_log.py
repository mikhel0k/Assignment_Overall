import json
from datetime import datetime
from pathlib import Path

from enums import AuditLevels


class AuditLog:
    def __init__(self):
        self._entries = []

    @property
    def entries(self):
        return self._entries.copy()

    def log(self, level, action, message="", transaction=None, client=None):
        if isinstance(level, AuditLevels):
            level = level.value
        entry = {
            "time": datetime.now(),
            "level": str(level).lower(),
            "action": action,
            "message": message,
            "transaction_id": transaction.id if transaction else None,
            "client_id": client.id if client else None,
        }
        self._entries.append(entry)
        return entry

    def filter(self, level=None, action=None, client_id=None):
        if isinstance(level, AuditLevels):
            level = level.value
        result = self._entries
        if level is not None:
            result = [entry for entry in result if entry["level"] == str(level).lower()]
        if action is not None:
            result = [entry for entry in result if entry["action"] == action]
        if client_id is not None:
            result = [entry for entry in result if entry["client_id"] == client_id]
        return result.copy()

    def save_to_file(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as file:
            json.dump(self._entries, file, ensure_ascii=False, indent=2, default=str)
        return path
