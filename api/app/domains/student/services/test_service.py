"""Бизнес-логика студенческого домена для работы с тестами."""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, List, Sequence

from sqlalchemy.orm import Session

from api.app.domains.admin.models.test import Test
from api.app.domains.admin.repositories.question_repository import QuestionRepository
from api.app.domains.admin.repositories.test_repository import TestRepository
from api.app.domains.student.repositories.test_result_repository import TestResultRepository
from api.app.domains.student.repositories.user_answer_repository import UserAnswerRepository
from api.app.domains.student.schemas.test import (
    AnswerSubmission,
    TestListItem,
    TestQuestionsResponse,
    TestSubmissionRequest,
    TestSubmissionResponse,
    TestResultDetailResponse,
    TestResultSummary,
)
from api.app.core.exceptions import TestNotFoundException


class StudentTestService:
    """Сервис для операций студента над тестами."""

    def __init__(self, db: Session):
        self.db = db
        self.test_repository = TestRepository(db)
        self.question_repository = QuestionRepository(db)
        self.test_result_repository = TestResultRepository(db)
        self.user_answer_repository = UserAnswerRepository(db)

    # ---------------------------- публичные методы -------------------------
    def list_active_tests(self) -> List[TestListItem]:
        tests = self.test_repository.get_active_tests()
        return [TestListItem.model_validate(test) for test in tests]

    def get_test_with_questions(self, slug: str) -> TestQuestionsResponse:
        test = self._get_active_test_by_slug(slug)
        questions = self.question_repository.get_by_test_id(test.id)

        return TestQuestionsResponse(
            slug=test.slug,
            name=test.name,
            description=test.description,
            questions=[
                {
                    "id": question.id,
                    "text": question.text,
                    "order": question.order,
                    "type": question.type,
                    "config": question.config,
                }
                for question in questions
            ],
        )

    def submit_test(
        self,
        *,
        slug: str,
        user_id: str,
        payload: TestSubmissionRequest,
    ) -> TestSubmissionResponse:
        test = self._get_active_test_by_slug(slug)
        questions = self.question_repository.get_by_test_id(test.id)
        question_map = {question.id: question for question in questions}

        if not questions:
            raise TestNotFoundException("Тест не содержит вопросов")

        answers = self._validate_answers(payload.answers, question_map)

        scores = self._calculate_scores(test=test, questions=questions, answers=answers)
        raw_data = {
            "answers": [
                {"question_id": ans.question_id, "answer_value": ans.answer_value}
                for ans in answers
            ]
        }

        try:
            result = self.test_result_repository.create(
                user_id=user_id,
                test_id=test.id,
                raw_data=raw_data,
                scores=scores,
            )

            answers_payload = [
                {
                    "test_result_id": result.id,
                    "user_id": user_id,
                    "question_id": answer.question_id,
                    "answer_value": answer.answer_value,
                }
                for answer in answers
            ]

            self.user_answer_repository.create_many(answers=answers_payload)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        self.db.refresh(result)

        return TestSubmissionResponse(
            result_id=result.id,
            test_slug=test.slug,
            test_name=test.name,
            scores=result.scores,
            created_at=result.created_at,
        )

    def list_completed_tests(self, user_id: str) -> List[TestResultSummary]:
        results = self.test_result_repository.list_by_user(user_id)
        mapped = []
        for result in results:
            test_name = result.test.name if result.test else ""
            test_slug = result.test.slug if result.test else ""
            mapped.append(
                TestResultSummary(
                    id=result.id,
                    test_slug=test_slug,
                    test_name=test_name,
                    scores=result.scores,
                    completed_at=result.created_at,
                )
            )
        return mapped

    def get_result_detail(self, *, user_id: str, result_id: int) -> TestResultDetailResponse:
        result = self.test_result_repository.get_by_id_for_user(result_id=result_id, user_id=user_id)
        if not result:
            raise TestNotFoundException("Результат теста не найден")

        test_name = result.test.name if result.test else ""
        test_slug = result.test.slug if result.test else ""

        return TestResultDetailResponse(
            id=result.id,
            test_slug=test_slug,
            test_name=test_name,
            scores=result.scores,
            raw_data=result.raw_data,
            created_at=result.created_at,
        )

    # -------------------------- приватные методы ---------------------------
    def _get_active_test_by_slug(self, slug: str) -> Test:
        test = self.test_repository.get_by_slug(slug)
        if not test or not test.is_active:
            raise TestNotFoundException(f"Тест с идентификатором '{slug}' не найден или отключен")
        return test

    def _validate_answers(
        self,
        answers: Sequence[AnswerSubmission],
        question_map: Dict[int, Any],
    ) -> List[AnswerSubmission]:
        missing_questions = [qid for qid in question_map if qid not in {a.question_id for a in answers}]
        if missing_questions:
            raise ValueError("Не на все вопросы получены ответы")

        for answer in answers:
            if answer.question_id not in question_map:
                raise ValueError(f"Вопрос {answer.question_id} не принадлежит текущему тесту")
        return list(answers)

    def _calculate_scores(
        self,
        *,
        test: Test,
        questions: Sequence[Any],
        answers: Sequence[AnswerSubmission],
    ) -> Dict[str, Any]:
        slug = (test.slug or "").lower()
        if "big" in slug and "five" in slug:
            return self._calculate_big_five_scores(questions, answers)
        if "mbti" in slug:
            return self._calculate_mbti_scores(questions, answers)
        return {"answers": [answer.answer_value for answer in answers]}

    def _calculate_big_five_scores(
        self,
        questions: Sequence[Any],
        answers: Sequence[AnswerSubmission],
    ) -> Dict[str, Any]:
        trait_scores: Dict[str, float] = defaultdict(float)
        trait_bounds: Dict[str, Dict[str, float]] = defaultdict(lambda: {"min": 0.0, "max": 0.0})

        answer_map = {ans.question_id: ans for ans in answers}

        for question in questions:
            trait = question.config.get("trait") if isinstance(question.config, dict) else None
            if not trait:
                continue

            raw_answer = answer_map[question.id].answer_value
            value = self._ensure_numeric(raw_answer)

            min_value = question.config.get("min_value", 1) if isinstance(question.config, dict) else 1
            max_value = question.config.get("max_value", 5) if isinstance(question.config, dict) else 5

            if isinstance(question.config, dict) and question.config.get("reverse_scored"):
                value = max_value + min_value - value

            trait_scores[trait] += value
            trait_bounds[trait]["min"] += min_value
            trait_bounds[trait]["max"] += max_value

        normalized: Dict[str, int] = {}
        for trait, score in trait_scores.items():
            min_score = trait_bounds[trait]["min"]
            max_score = trait_bounds[trait]["max"]
            if max_score <= min_score:
                normalized[trait] = 0
                continue
            normalized_score = int(round((score - min_score) / (max_score - min_score) * 100))
            normalized[trait] = max(0, min(100, normalized_score))

        return {"traits": normalized}

    def _calculate_mbti_scores(
        self,
        questions: Sequence[Any],
        answers: Sequence[AnswerSubmission],
    ) -> Dict[str, Any]:
        dimensions: Dict[str, Dict[str, Any]] = {}
        answer_map = {ans.question_id: ans for ans in answers}

        for question in questions:
            config = question.config if isinstance(question.config, dict) else {}
            dimension = config.get("dimension") or config.get("axis")
            if not dimension or len(dimension) < 2:
                continue

            left_label = config.get("left_option") or config.get("option_a") or dimension[0]
            right_label = config.get("right_option") or config.get("option_b") or dimension[1]

            raw_answer = answer_map[question.id].answer_value
            if isinstance(raw_answer, dict):
                choice = raw_answer.get("value") or raw_answer.get("choice")
            else:
                choice = raw_answer

            entry = dimensions.setdefault(
                dimension,
                {
                    "labels": {"left": left_label, "right": right_label},
                    "counts": {"left": 0, "right": 0},
                },
            )

            if choice == left_label:
                entry["counts"]["left"] += 1
            elif choice == right_label:
                entry["counts"]["right"] += 1

        mbti_letters: List[str] = []
        for dimension, data in dimensions.items():
            left_label = data["labels"]["left"]
            right_label = data["labels"]["right"]
            counts = data["counts"]
            if counts["left"] >= counts["right"]:
                mbti_letters.append(str(left_label)[0])
            else:
                mbti_letters.append(str(right_label)[0])

        mbti_type = "".join(mbti_letters) if mbti_letters else ""

        return {"mbti_type": mbti_type, "dimensions": dimensions}

    @staticmethod
    def _ensure_numeric(value: Any) -> float:
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str) and value.isdigit():
            return float(value)
        raise ValueError("Ответ должен быть числовым значением")

