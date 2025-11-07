"""TestResult model for student domain."""

from sqlalchemy import Column, DateTime, ForeignKey, Integer, JSON, String, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from api.app.core.database import Base


class TestResult(Base):
    """Aggregated result of a completed psychological test."""

    __tablename__ = "test_results"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(100), nullable=False, index=True)
    test_id = Column(Integer, ForeignKey("tests.id", ondelete="CASCADE"), nullable=False, index=True)
    raw_data = Column(JSON, nullable=False)
    scores = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    test = relationship("Test", lazy="joined")
    answers = relationship(
        "UserAnswer",
        back_populates="test_result",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        Index("idx_test_results_user", "user_id"),
        Index("idx_test_results_test", "test_id"),
    )

    def __repr__(self) -> str:
        return f"<TestResult(id={self.id}, user_id='{self.user_id}', test_id={self.test_id})>"

