"""Question and answer endpoint backed by read-only railway MCP tools."""
from fastapi import APIRouter, HTTPException, status

from app.schemas import RailwayQuestionRequest, RailwayQuestionResponse
from app.services.gemini_qa_service import answer_custom_question

router = APIRouter(prefix="/qa", tags=["Railway Q&A"])


@router.post("/ask", response_model=RailwayQuestionResponse, summary="Ask about a train")
def ask_railway_question(request: RailwayQuestionRequest) -> RailwayQuestionResponse:
    try:
        answer = answer_custom_question(
            request.question,
            request.context_train_number,
            [item.model_dump() for item in request.history],
        )
        train_number = request.context_train_number
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    return RailwayQuestionResponse(answer=answer, train_number=train_number)
