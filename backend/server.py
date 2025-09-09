from fastapi import FastAPI, APIRouter, HTTPException, Body
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime
import httpx
from docx import Document
import tempfile
import requests
import re

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Emergent LLM config (OpenAI-compatible schema expected)
EMERGENT_LLM_KEY = os.getenv("EMERGENT_LLM_KEY")
EMERGENT_LLM_BASE_URL = os.getenv("EMERGENT_LLM_BASE_URL")  # e.g. https://<emergent-base>/openai/v1
EMERGENT_LLM_MODEL = os.getenv("EMERGENT_LLM_MODEL", "gpt-4o-mini")
DEMO_MODE = os.getenv("DEMO_MODE", "0") == "1"

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


# Define Models
class StatusCheck(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class StatusCheckCreate(BaseModel):
    client_name: str

class ChatMessage(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    messages: List[ChatMessage]
    stream: Optional[bool] = False
    temperature: Optional[float] = 0.3
    max_tokens: Optional[int] = 400

class ChatResponse(BaseModel):
    message: str
    model: str
    context_snippets: Optional[List[str]] = None

class IngestRequest(BaseModel):
    url: str
    source: Optional[str] = None

# Utilities
LOGGER = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def _simple_chunk_text(text: str, max_len: int = 800) -> List[str]:
    text = re.sub(r"\s+", " ", text).strip()
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + max_len, len(text))
        # try to cut on sentence boundary
        period = text.rfind('. ', start, end)
        if period == -1 or period <= start + 100:
            cut = end
        else:
            cut = period + 1
        chunks.append(text[start:cut].strip())
        start = cut
    return [c for c in chunks if c]

async def _build_context(last_user_msg: str, k: int = 5) -> List[str]:
    # naive keyword scoring from stored kb chunks
    words = set([w.lower() for w in re.findall(r"[a-zA-Z0-9]+", last_user_msg)])
    cursor = db.kb_chunks.find({}, {"text": 1}).limit(1000)
    items = await cursor.to_list(length=1000)
    scored = []
    for it in items:
        t = it.get("text", "")
        t_words = set([w.lower() for w in re.findall(r"[a-zA-Z0-9]+", t)])
        score = len(words.intersection(t_words))
        if score > 0:
            scored.append((score, t))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [t for _, t in scored[:k]]

async def _emergent_chat_call(messages: List[dict], temperature: float, max_tokens: int) -> dict:
    """Try multiple OpenAI-compatible routes against Emergent base URL.
    Order:
    1) /chat/completions (OpenAI Chat Completions)
    2) /responses (OpenAI Responses API shape)
    3) /completions (legacy prompt-based)
    Returns parsed JSON on success, raises HTTPException on failure.
    """
    if not EMERGENT_LLM_BASE_URL:
        raise HTTPException(status_code=500, detail="EMERGENT_LLM_BASE_URL not configured on server")

    headers = {
        "Authorization": f"Bearer {EMERGENT_LLM_KEY}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

    base = EMERGENT_LLM_BASE_URL.rstrip('/')

    async with httpx.AsyncClient(timeout=60) as client_http:
        # 1) Chat Completions
        body_chat = {
            "model": EMERGENT_LLM_MODEL,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }
        url_chat = f"{base}/chat/completions"
        r = await client_http.post(url_chat, headers=headers, json=body_chat)
        if r.status_code < 400:
            try:
                return r.json()
            except Exception:
                raise HTTPException(status_code=502, detail="Invalid JSON from LLM (chat/completions)")

        # 2) Responses API
        body_responses = {
            "model": EMERGENT_LLM_MODEL,
            "input": messages,
            "temperature": temperature,
            "max_output_tokens": max_tokens,
            "stream": False,
        }
        url_resp = f"{base}/responses"
        r2 = await client_http.post(url_resp, headers=headers, json=body_responses)
        if r2.status_code < 400:
            try:
                data = r2.json()
            except Exception:
                raise HTTPException(status_code=502, detail="Invalid JSON from LLM (responses)")
            # Try to normalize
            msg_text = None
            try:
                outputs = data.get('output') or data.get('outputs')
                if outputs and isinstance(outputs, list):
                    content = outputs[0].get('content') if isinstance(outputs[0], dict) else None
                    if content and isinstance(content, list):
                        text_part = content[0].get('text') if isinstance(content[0], dict) else None
                        if text_part and isinstance(text_part, dict):
                            msg_text = text_part.get('value')
            except Exception:
                msg_text = None
            data_normalized = {
                "id": data.get('id', ''),
                "object": "chat.completion",
                "created": data.get('created', int(datetime.utcnow().timestamp())),
                "model": data.get('model', EMERGENT_LLM_MODEL),
                "choices": [
                    {"index": 0, "message": {"role": "assistant", "content": msg_text or ""}, "finish_reason": "stop"}
                ],
            }
            return data_normalized

        # 3) Legacy completions with prompt
        prompt = "\n".join([f"{m['role'].upper()}: {m['content']}" for m in messages])
        url_comp = f"{base}/completions"
        body_comp = {
            "model": EMERGENT_LLM_MODEL,
            "prompt": prompt,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": False,
        }
        r3 = await client_http.post(url_comp, headers=headers, json=body_comp)
        if r3.status_code < 400:
            try:
                d3 = r3.json()
            except Exception:
                raise HTTPException(status_code=502, detail="Invalid JSON from LLM (completions)")
            text = None
            try:
                choices = d3.get('choices', [])
                if choices and isinstance(choices, list):
                    text = choices[0].get('text')
            except Exception:
                text = None
            return {
                "id": d3.get('id', ''),
                "object": "chat.completion",
                "created": d3.get('created', int(datetime.utcnow().timestamp())),
                "model": d3.get('model', EMERGENT_LLM_MODEL),
                "choices": [
                    {"index": 0, "message": {"role": "assistant", "content": text or ""}, "finish_reason": "stop"}
                ],
            }

        # Bubble up the first error payload for clarity
        try:
            raise HTTPException(status_code=r.status_code, detail=r.json())
        except Exception:
            raise HTTPException(status_code=r.status_code, detail=r.text)

# Routes
@api_router.get("/")
async def root():
    return {"message": "Hello World"}

@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    status_dict = input.dict()
    status_obj = StatusCheck(**status_dict)
    _ = await db.status_checks.insert_one(status_obj.dict())
    return status_obj

@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    status_checks = await db.status_checks.find().to_list(1000)
    return [StatusCheck(**status_check) for status_check in status_checks]

@api_router.post("/ingest")
async def ingest_doc(payload: IngestRequest):
    """
    Download a .docx file from URL, extract text, split into chunks and store in MongoDB.
    """
    url = payload.url
    source = payload.source or url
    try:
        resp = requests.get(url, timeout=30)
        resp.raise_for_status()
        with tempfile.NamedTemporaryFile(delete=False, suffix='.docx') as tmp:
            tmp.write(resp.content)
            tmp_path = tmp.name
        doc = Document(tmp_path)
        paragraphs = [p.text for p in doc.paragraphs if p.text and p.text.strip()]
        full_text = "\n".join(paragraphs)
        chunks = _simple_chunk_text(full_text, max_len=900)
        # clear existing for this source
        await db.kb_chunks.delete_many({"source": source})
        docs = [{"text": c, "source": source, "createdAt": datetime.utcnow()} for c in chunks]
        if docs:
            await db.kb_chunks.insert_many(docs)
        return {"ok": True, "chunks": len(docs)}
    except Exception as e:
        LOGGER.exception("Ingest failed")
        raise HTTPException(status_code=400, detail=str(e))

@api_router.post("/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest):
    # Validate config
    if not EMERGENT_LLM_KEY and not DEMO_MODE:
        raise HTTPException(status_code=500, detail="EMERGENT_LLM_KEY not configured on server")

    if not payload.messages:
        raise HTTPException(status_code=422, detail="messages cannot be empty")

    user_msgs = [m for m in payload.messages if m.role == 'user']
    last_user = user_msgs[-1].content if user_msgs else payload.messages[-1].content

    context_snippets: List[str] = await _build_context(last_user)

    system_prompt = (
        "You are Haply Bot, an AI assistant for Homeowners and HOA boards. "
        "Use the provided context to answer precisely. If the answer isn't in the context, say you don't know.\n\n"
        f"Context:\n{os.linesep.join(['- ' + s for s in context_snippets])}\n\n"
        "Answer user clearly and concisely."
    )

    openai_messages = [{"role": "system", "content": system_prompt}] + [m.dict() for m in payload.messages]

    # If DEMO_MODE, bypass external LLM
    if DEMO_MODE:
        demo = "Here's what I found from your HOA docs:\n" + "\n".join([f"- {s}" for s in context_snippets[:3]])
        return ChatResponse(message=demo, model="demo-mode", context_snippets=context_snippets[:3])

    # Else call Emergent
    try:
        data = await _emergent_chat_call(openai_messages, payload.temperature or 0.3, payload.max_tokens or 400)
        message = data.get('choices', [{}])[0].get('message', {}).get('content', '')
        model_used = data.get('model', EMERGENT_LLM_MODEL)
        if not message:
            # Fallback to demo-like answer if model responded empty
            fallback = "Here's what I found from your HOA docs:\n" + "\n".join([f"- {s}" for s in context_snippets[:3]])
            return ChatResponse(message=fallback, model=model_used, context_snippets=context_snippets[:3])
        return ChatResponse(message=message, model=model_used, context_snippets=context_snippets)
    except HTTPException as he:
        # Graceful fallback: serve demo answer instead of 500
        demo = "(Demo fallback) Here's what I found from your HOA docs:\n" + "\n".join([f"- {s}" for s in context_snippets[:3]])
        return ChatResponse(message=demo, model="demo-fallback", context_snippets=context_snippets[:3])
    except Exception as e:
        LOGGER.exception("Chat failed")
        # Last-resort fallback
        demo = "(Demo fallback) Here's what I found from your HOA docs:\n" + "\n".join([f"- {s}" for s in context_snippets[:3]])
        return ChatResponse(message=demo, model="demo-fallback", context_snippets=context_snippets[:3])

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.get("/health")
async def health():
    return {
        "ok": True,
        "model": EMERGENT_LLM_MODEL,
        "has_key": bool(EMERGENT_LLM_KEY),
        "has_base": bool(EMERGENT_LLM_BASE_URL),
        "demo_mode": DEMO_MODE,
    }

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()