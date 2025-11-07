"""Repository for storing user answers."""

from typing import Iterable, List

from sqlalchemy.orm import Session

from api.app.domains.student.models.user_answer import UserAnswer


class UserAnswerRepository:
    """Helpers for batch persisting user answers."""

    def __init__(self, db: Session):
        self.db = db

    def create_many(self, *, answers: Iterable[dict]) -> List[UserAnswer]:
        """Store multiple answers at once.

        Each item in `answers` must provide keys: `test_result_id`, `user_id`,
        `question_id`, `answer_value`.
        """

        instances: List[UserAnswer] = []
        for payload in answers:
            instance = UserAnswer(**payload)
            self.db.add(instance)
            instances.append(instance)

        self.db.flush()
        return instances

