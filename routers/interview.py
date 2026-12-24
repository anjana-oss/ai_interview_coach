
import asyncio
import json
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from providers.gemini_provider import evaluate_answer

router=APIRouter()
class StreamEvalRequest(BaseModel):
    question: str
    answer: str


@router.post("/evaluate/stream")
async def evaluate_answer_stream(payload: StreamEvalRequest):
    """Stream evaluation feedback in real time using Server-Sent Events (SSE)."""

    async def event_generator():
    
        yield f"data: {json.dumps({'type': 'status', 'message': 'Evaluating answer...'})}\n\n"

       
        result = await asyncio.to_thread(
            evaluate_answer, payload.question, payload.answer
        )

        
        score = getattr(result, "score", None)
        if score is not None:
            yield f"data: {json.dumps({'type': 'score', 'score': score})}\n\n"

        
        feedback = (
            getattr(result, "feedback", None)
            or getattr(result, "improvement", None)
            or str(result)
        )
        words = feedback.split(" ")
        for i in range(0, len(words), 4):
            chunk = " ".join(words[i : i + 4]) + " "
            yield f"data: {json.dumps({'type': 'token', 'content': chunk})}\n\n"
            await asyncio.sleep(0.03)

        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )