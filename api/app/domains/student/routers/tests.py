"""Маршруты для студенческого домена: работа с тестами."""

from typing import List

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from api.app.core.database import get_db
from api.app.core.exceptions import TestNotFoundException
from api.app.domains.student.schemas.test import (
    TestListItem,
    TestQuestionsResponse,
    TestSubmissionRequest,
    TestSubmissionResponse,
    TestResultDetailResponse,
    TestResultSummary,
)
from api.app.domains.student.services.test_service import StudentTestService


router = APIRouter(tags=["student", "tests"])


def get_current_user_id(x_user_id: str = Header(..., alias="X-User-ID")) -> str:
    if not x_user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Заголовок X-User-ID обязателен",
        )
    return x_user_id


@router.get("/tests", response_model=List[TestListItem])
async def list_active_tests(
    db: Session = Depends(get_db),
    _user_id: str = Depends(get_current_user_id),
):
    service = StudentTestService(db)
    return service.list_active_tests()


@router.get("/tests/{slug}", response_model=TestQuestionsResponse)
async def get_test_questions(
    slug: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    service = StudentTestService(db)
    try:
        return service.get_test_with_questions(slug)
    except TestNotFoundException as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.post("/tests/{slug}/submit", response_model=TestSubmissionResponse)
async def submit_test(
    slug: str,
    payload: TestSubmissionRequest,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    service = StudentTestService(db)
    try:
        return service.submit_test(slug=slug, user_id=user_id, payload=payload)
    except TestNotFoundException as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))


@router.get("/profile/tests", response_model=List[TestResultSummary])
async def list_completed_tests(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    service = StudentTestService(db)
    return service.list_completed_tests(user_id)


@router.get("/profile/tests/{result_id}", response_model=TestResultDetailResponse)
async def get_test_result_detail(
    result_id: int,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    service = StudentTestService(db)
    try:
        return service.get_result_detail(user_id=user_id, result_id=result_id)
    except TestNotFoundException as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))

