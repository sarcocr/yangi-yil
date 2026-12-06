"""Tree + friend-quiz rules (in-memory reference implementation).
The FastAPI layer will map the same rules onto PostgreSQL."""
import random, secrets
from datetime import datetime
from .scoring import QUESTIONS_PER_TREE, score, tier, rank

class TreeError(Exception):
    pass

class TreeService:
    def __init__(self, question_ids: list[str], rng: random.Random | None = None):
        self.bank = list(question_ids)
        self.rng = rng or random.SystemRandom()
        self.trees: dict[str, dict] = {}

    def create_tree(self, owner_id: int, owner_name: str, answers_by_qid: dict[str, int] | None = None) -> str:
        """Owner gets 10 server-chosen questions; answers supplied later via set_owner_answers."""
        qids = self.rng.sample(self.bank, QUESTIONS_PER_TREE)
        tid = secrets.token_urlsafe(6)
        self.trees[tid] = {"owner": owner_id, "owner_name": owner_name, "qids": qids,
                           "correct": None, "attempts": {}, "wishes": {}}
        return tid

    def questions_for(self, tid: str) -> list[str]:
        return list(self._t(tid)["qids"])

    def set_owner_answers(self, tid: str, owner_id: int, answers: list[int]) -> None:
        t = self._t(tid)
        if t["owner"] != owner_id:
            raise TreeError("not the owner")
        if t["correct"] is not None:
            raise TreeError("answers already set")
        if len(answers) != QUESTIONS_PER_TREE or any(a not in (0, 1, 2, 3) for a in answers):
            raise TreeError("need 10 answers, each 0-3")
        t["correct"] = list(answers)

    def friend_submit(self, tid: str, friend_id: int, friend_name: str, answers: list[int],
                      wish: str, now: datetime) -> dict:
        t = self._t(tid)
        if t["correct"] is None:
            raise TreeError("tree not ready")
        if friend_id == t["owner"]:
            raise TreeError("owner cannot play own tree")
        if friend_id in t["attempts"]:
            raise TreeError("already participated")
        if len(answers) != QUESTIONS_PER_TREE or any(a not in (0, 1, 2, 3) for a in answers):
            raise TreeError("need 10 answers, each 0-3")
        pts = score(t["correct"], answers)
        t["attempts"][friend_id] = {"friend_id": friend_id, "name": friend_name[:40], "score": pts,
                                    "tier": tier(pts), "wish": (wish or "").strip()[:200],
                                    "submitted_at": now}
        # Result for the friend: own score only, never the owner's answers.
        return {"score": pts, "tier": tier(pts)}

    def owner_view(self, tid: str, owner_id: int) -> list[dict]:
        t = self._t(tid)
        if t["owner"] != owner_id:
            raise TreeError("not the owner")
        return rank([dict(a) for a in t["attempts"].values()])

    def public_view(self, tid: str) -> dict:
        """What anyone opening the link sees BEFORE answering: no answers, no scores of others' answers."""
        t = self._t(tid)
        return {"owner_name": t["owner_name"], "questions": list(t["qids"]),
                "friends": len(t["attempts"]), "ready": t["correct"] is not None}

    def _t(self, tid):
        if tid not in self.trees:
            raise TreeError("tree not found")
        return self.trees[tid]
