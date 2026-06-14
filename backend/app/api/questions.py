from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import func, select

from ..core.database import async_session
from ..models.question import Question
from ..schemas.question import QuestionDetail, QuestionListOut

router = APIRouter(prefix="/questions", tags=["questions"])


@router.get("", response_model=QuestionListOut)
async def list_questions(
    document_id: str | None = Query(None),
    type: str | None = Query(None, alias="type"),
    page: int = 1,
    per_page: int = 50,
):
    async with async_session() as session:
        conditions = []
        if document_id:
            conditions.append(Question.document_id == document_id)
        if type:
            conditions.append(Question.question_type == type)

        count_q = select(func.count(Question.id))
        if conditions:
            count_q = count_q.where(*conditions)
        total = (await session.execute(count_q)).scalar() or 0

        q = select(Question).order_by(Question.order_index)
        if conditions:
            q = q.where(*conditions)
        q = q.offset((page - 1) * per_page).limit(per_page)

        questions = (await session.execute(q)).scalars().all()

        return QuestionListOut(
            data=[QuestionDetail.model_validate(q) for q in questions],
            total=total,
        )


@router.get("/{question_id}", response_model=QuestionDetail)
async def get_question(question_id: str):
    async with async_session() as session:
        q = await session.get(Question, question_id)
        if not q:
            raise HTTPException(404, "题目不存在")
        return QuestionDetail.model_validate(q)
