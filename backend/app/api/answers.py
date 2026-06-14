from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from ..core.database import async_session
from ..models.answer import Answer
from ..models.question import Question
from ..schemas.answer import AnswerOut
from ..services.generator import generate_answer

router = APIRouter(tags=["answers"])


@router.get("/questions/{question_id}/answer", response_model=AnswerOut)
async def get_answer(question_id: str):
    async with async_session() as session:
        question = await session.get(Question, question_id)
        if not question:
            raise HTTPException(404, "题目不存在")

        # Check if answer already exists
        existing = (await session.execute(
            select(Answer).where(Answer.question_id == question_id)
        )).scalar_one_or_none()

        if existing:
            return AnswerOut.model_validate(existing)

        # Check if question has extracted answer
        if question.extracted_answer:
            answer = Answer(
                question_id=question_id,
                source="extracted",
                content=question.extracted_answer,
                explanation=question.extracted_explanation,
            )
            session.add(answer)
            await session.commit()
            await session.refresh(answer)
            return AnswerOut.model_validate(answer)

        # Generate via AI
        source, content, explanation = await generate_answer(question)
        answer = Answer(
            question_id=question_id,
            source=source,
            content=content,
            explanation=explanation,
        )
        session.add(answer)
        await session.commit()
        await session.refresh(answer)
        return AnswerOut.model_validate(answer)
