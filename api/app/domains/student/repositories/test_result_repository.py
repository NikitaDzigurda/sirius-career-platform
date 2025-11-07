"""Repository for student test results."""

from typing import List, Optional

from sqlalchemy.orm import Session

from api.app.domains.student.models.test_result import TestResult


class TestResultRepository:
    """Data-access helpers for `TestResult` entities."""

    def __init__(self, db: Session):
        self.db = db

    def create(self, *, user_id: str, test_id: int, raw_data, scores) -> TestResult:
        """Persist new test result."""

        result = TestResult(
            user_id=user_id,
            test_id=test_id,
            raw_data=raw_data,
            scores=scores,
        )
        self.db.add(result)
        self.db.flush()
        return result

    def list_by_user(self, user_id: str) -> List[TestResult]:
        """Return results for the provided user ordered by creation date desc."""

        return (
            self.db.query(TestResult)
            .filter(TestResult.user_id == user_id)
            .order_by(TestResult.created_at.desc())
            .all()
        )

    def get_by_id_for_user(self, *, result_id: int, user_id: str) -> Optional[TestResult]:
        """Return concrete result owned by the given user."""

        return (
            self.db.query(TestResult)
            .filter(TestResult.id == result_id, TestResult.user_id == user_id)
            .first()
        )

    def exists_for_test(self, test_id: int) -> bool:
        """Check if any results exist for the specified test id."""

        return self.db.query(TestResult.id).filter(TestResult.test_id == test_id).first() is not None

