import logging
import json
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from fastapi.responses import StreamingResponse

from src.agent import agent
from src.tools import warm_up


logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(_: FastAPI):
    warm_up()
    yield


app = FastAPI(title="PharmaAssist API", version="1.0.0", lifespan=lifespan)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


@app.get("/api/health")
async def health():
    return {"status": "ok"}


def _event(data: dict[str, str | bool]) -> str:
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"


def _text_from_chunk(chunk) -> str:
    content = getattr(chunk, "content", "")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            block["text"]
            for block in content
            if isinstance(block, dict)
            and block.get("type") == "text"
            and isinstance(block.get("text"), str)
        )
    return ""


def _stream_response(message: str):
    try:
        for chunk, metadata in agent.stream(
            {"messages": [{"role": "user", "content": message}]},
            stream_mode="messages",
        ):
            node = metadata.get("langgraph_node", "")
            # "model" streams LLM tokens; the guardrail node emits a refusal.
            if node != "model" and not node.startswith("input_guardrail"):
                continue

            text = _text_from_chunk(chunk)
            if text:
                yield _event({"token": text})
        yield _event({"done": True})
    except Exception:
        logger.exception("Assistant streaming request failed")
        yield _event({"error": "The assistant could not process your request."})


@app.post("/api/chat")
def chat(request: ChatRequest):
    message = request.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="Message must not be blank.")

    return StreamingResponse(
        _stream_response(message),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
