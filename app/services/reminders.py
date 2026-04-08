from __future__ import annotations

import uuid
from datetime import datetime
from typing import Dict, List, Optional


class Reminder:
    def __init__(self, title: str, when_iso: str) -> None:
        self.id = str(uuid.uuid4())
        self.title = title
        # validate/normalize ISO datetime
        try:
            self.when = datetime.fromisoformat(when_iso)
        except Exception:
            # allow seconds-less ISO
            self.when = datetime.fromisoformat(when_iso.replace("Z", "+00:00"))

    def to_dict(self) -> Dict[str, str]:
        return {
            "id": self.id,
            "title": self.title,
            "when": self.when.isoformat(),
        }


class ReminderStore:
    def __init__(self) -> None:
        self._items: Dict[str, Reminder] = {}

    def create(self, title: str, when_iso: str) -> Dict[str, str]:
        item = Reminder(title=title, when_iso=when_iso)
        self._items[item.id] = item
        return item.to_dict()

    def list(self) -> List[Dict[str, str]]:
        return [r.to_dict() for r in sorted(self._items.values(), key=lambda x: x.when)]

    def delete(self, rid: str) -> bool:
        return self._items.pop(rid, None) is not None


store = ReminderStore()



