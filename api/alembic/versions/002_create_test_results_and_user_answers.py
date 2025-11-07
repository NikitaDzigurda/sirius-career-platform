"""Create test results and user answers tables

Revision ID: 002
Revises: 001
Create Date: 2025-11-07 00:00:00.000000
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "002"
down_revision = "001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "test_results",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.String(length=100), nullable=False),
        sa.Column("test_id", sa.Integer(), nullable=False),
        sa.Column("raw_data", sa.JSON(), nullable=False),
        sa.Column("scores", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["test_id"], ["tests.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_test_results_user", "test_results", ["user_id"], unique=False)
    op.create_index("idx_test_results_test", "test_results", ["test_id"], unique=False)

    op.create_table(
        "user_answers",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("test_result_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.String(length=100), nullable=False),
        sa.Column("question_id", sa.Integer(), nullable=False),
        sa.Column("answer_value", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["question_id"], ["questions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["test_result_id"], ["test_results.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("test_result_id", "question_id", name="uq_user_answer_result_question"),
    )
    op.create_index("idx_user_answers_user", "user_answers", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index("idx_user_answers_user", table_name="user_answers")
    op.drop_constraint("uq_user_answer_result_question", "user_answers", type_="unique")
    op.drop_table("user_answers")

    op.drop_index("idx_test_results_test", table_name="test_results")
    op.drop_index("idx_test_results_user", table_name="test_results")
    op.drop_table("test_results")

