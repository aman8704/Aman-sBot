import os
from collections import defaultdict
from pathlib import Path
from threading import Lock
from uuid import uuid4

import dotenv
from fastapi import FastAPI, HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from openai import OpenAI
from pydantic import BaseModel, Field

dotenv.load_dotenv()

SYSTEM_PROMPT = (
    "You are a helpful assistant. Your name is AmansBot. "
    "Introduce yourself in the first message. Give short, helpful answers."
)
MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
MAX_HISTORY_MESSAGES = 20
STATIC_DIR = Path(__file__).parent / "static"


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4_000)
    conversation_id: str | None = Field(
        default=None,
        description="Omit on the first message; reuse the returned value afterwards.",
    )


class ChatResponse(BaseModel):
    answer: str
    conversation_id: str


app = FastAPI(title="AmansBot API", version="1.0.0")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
_conversations: dict[str, list[dict[str, str]]] = defaultdict(
    lambda: [{"role": "system", "content": SYSTEM_PROMPT}]
)
_conversation_lock = Lock()


def get_client() -> OpenAI:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=500,
            detail="GROQ_API_KEY is not configured on the server.",
        )
    return OpenAI(api_key=api_key, base_url="https://api.groq.com/openai/v1")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    conversation_id = request.conversation_id or str(uuid4())
    message = request.message.strip()
    if not message:
        raise HTTPException(status_code=422, detail="Message cannot be blank.")

    # Hold the lock while taking a snapshot, but never while waiting for Groq.
    with _conversation_lock:
        messages = list(_conversations[conversation_id])
        messages.append({"role": "user", "content": message})

    client = get_client()
    try:
        completion = await run_in_threadpool(
            client.chat.completions.create,
            model=MODEL,
            messages=messages,
        )
    except Exception as error:
        raise HTTPException(status_code=502, detail="The AI provider is unavailable.") from error

    answer = completion.choices[0].message.content or "I couldn't generate a response."
    with _conversation_lock:
        updated_messages = messages + [{"role": "assistant", "content": answer}]
        # Preserve the system prompt plus the most recent user/assistant turns.
        _conversations[conversation_id] = [updated_messages[0]] + updated_messages[
            -(MAX_HISTORY_MESSAGES - 1) :
        ]

    return ChatResponse(answer=answer, conversation_id=conversation_id)
