"""Time-locked letters box. Unlock is decided on the server clock only."""
from dataclasses import dataclass, field
from datetime import datetime
from .timeutil import TASHKENT, new_year_unlock

MAX_LETTER_CHARS = 1000
MAX_PER_SENDER_PER_BOX = 3

class LetterError(Exception):
    pass

@dataclass
class Letter:
    sender_id: int
    sender_name: str
    text: str
    created_at: datetime
    reported: bool = False

@dataclass
class Box:
    owner_id: int
    year: int
    letters: list = field(default_factory=list)

    @property
    def unlock_at(self) -> datetime:
        return new_year_unlock(self.year)

    def is_open(self, now: datetime) -> bool:
        return now >= self.unlock_at

    def send(self, sender_id: int, sender_name: str, text: str, now: datetime) -> None:
        if sender_id == self.owner_id:
            raise LetterError("cannot write to your own box")
        text = (text or "").strip()
        if not text:
            raise LetterError("empty letter")
        if len(text) > MAX_LETTER_CHARS:
            raise LetterError("letter too long")
        if self.is_open(now):
            raise LetterError("box already open")
        if sum(1 for l in self.letters if l.sender_id == sender_id) >= MAX_PER_SENDER_PER_BOX:
            raise LetterError("sender limit reached")
        self.letters.append(Letter(sender_id, sender_name.strip()[:40], text, now))

    def view(self, now: datetime) -> dict:
        """What the OWNER may see. Locked => hints only, never text or full names."""
        if self.is_open(now):
            return {"open": True, "count": len(self.letters),
                    "letters": [{"from": l.sender_name, "text": l.text,
                                 "at": l.created_at.astimezone(TASHKENT).isoformat()}
                                for l in self.letters if not l.reported]}
        remaining = self.unlock_at - now
        return {"open": False, "count": len(self.letters),
                "opens_in_seconds": int(remaining.total_seconds()),
                "hints": [{"initial": (l.sender_name[:1] or "?").upper(),
                           "at": l.created_at.astimezone(TASHKENT).isoformat()}
                          for l in self.letters]}
