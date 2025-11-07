"""UserAnswer model for student domain."""

from sqlalchemy import Column, DateTime, ForeignKey, Integer, JSON, String, UniqueConstraint, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from api.app.core.database import Base


class UserAnswer(Base):
    """Stores a single answer provided by a user for a specific question."""

    __tablename__ = "user_answers"

    id = Column(Integer, primary_key=True, index=True)
    test_result_id = Column(Integer, ForeignKey("test_results.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(String(100), nullable=False, index=True)
    question_id = Column(Integer, ForeignKey("questions.id", ondelete="CASCADE"), nullable=False)
    answer_value = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    test_result = relationship("TestResult", back_populates="answers")
    question = relationship("Question", lazy="joined")

    __table_args__ = (
        UniqueConstraint("test_result_id", "question_id", name="uq_user_answer_result_question"),
        Index("idx_user_answers_user", "user_id"),
    )

    def __repr__(self) -> str:
        return f"<UserAnswer(id={self.id}, user_id='{self.user_id}', question_id={self.question_id})>"

