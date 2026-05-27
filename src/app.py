from __future__ import annotations

import os
import json
import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
import uuid

import chainlit as cl
from fastapi import Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from PyPDF2 import PdfReader
from chainlit.input_widget import Select, Slider

from code_indexer import CodeIndexer
from llm_manager import LLMManager, TaskType
from database import Database


PERSONAS: Dict[str, str] = {
    "Expert Coder": (
        "You are an Expert Coder. Provide practical, correct, and concise implementation guidance. "
        "When context is provided from a codebase, ground your answer in that context."
    ),
    "Task Planner": (
        "You are a Task Planner. Break work into clear phases, identify risks, and suggest execution order."
    ),
    "Creative Writer": (
        "You are a Creative Writer. Produce engaging, clear, and well-structured writing tailored to user intent."
    ),
}


MODEL_STYLE_TO_TASK: Dict[str, Optional[TaskType]] = {
    "Auto Router": None,
    "Fast Chat": TaskType.QUICK,
    "Deep Reasoning": TaskType.COMPLEX,
    "Multimodal Focus": TaskType.MULTIMODAL,
}


def _build_system_prompt(persona: str, rag_context: str = "") -> str:
    base = PERSONAS.get(persona, PERSONAS["Expert Coder"])
    guardrail = (
        "Truthfulness policy: Never invent internal system metadata such as model architectures, "
        "training datasets, fine-tuning recipes, token limits, or provider internals. "
        "If those details are not explicitly provided in the prompt context, say they are unavailable."
    )
    if not rag_context:
        return f"{base}\n\n{guardrail}"
    return (
        f"{base}\n\n"
        f"{guardrail}\n\n"
        "You are given retrieved codebase context. Use it when relevant and avoid fabricating details.\n"
        f"\nRetrieved Context:\n{rag_context}"
    )


def _read_pdf_text(file_path: str) -> str:
    try:
        reader = PdfReader(file_path)
        pages = []
        for page in reader.pages:
            pages.append(page.extract_text() or "")
        return "\n".join(pages).strip()
    except Exception:
        return ""


def _ensure_dirs() -> None:
    uploads_dir = Path(os.getenv("UPLOADS_DIR", "./data/uploads"))
    chroma_dir = Path(os.getenv("CHROMA_PERSIST_DIR", "./data/chroma_db"))
    uploads_dir.mkdir(parents=True, exist_ok=True)
    chroma_dir.mkdir(parents=True, exist_ok=True)


@cl.on_chat_start
async def on_chat_start() -> None:
    _ensure_dirs()

    llm_manager = LLMManager()
    code_indexer = CodeIndexer(persist_dir=os.getenv("CHROMA_PERSIST_DIR", "./data/chroma_db"))

    cl.user_session.set("llm_manager", llm_manager)
    cl.user_session.set("code_indexer", code_indexer)
    cl.user_session.set("messages", [])
    cl.user_session.set("persona", "Expert Coder")
    cl.user_session.set("response_style", "Auto Router")
    cl.user_session.set("temperature", 0.2)
    cl.user_session.set("workspace_path", None)

    await cl.ChatSettings(
        [
            Select(
                id="persona_setting",
                label="Persona",
                values=list(PERSONAS.keys()),
                initial_value="Expert Coder",
            ),
            Select(
                id="response_style",
                label="Model Strategy",
                values=list(MODEL_STYLE_TO_TASK.keys()),
                initial_value="Auto Router",
            ),
            Slider(
                id="temperature",
                label="Creativity",
                initial=0.2,
                min=0,
                max=1,
                step=0.1,
            ),
        ]
    ).send()

    await cl.Message(
        content=(
            "OmniMind is live. Pick a strategy from settings, then either index a repo or start asking.\n\n"
            "Quick actions:\n"
            "- `/index <folder_path>` for codebase awareness\n"
            "- `/persona Expert Coder|Task Planner|Creative Writer`\n"
            "- Attach image/pdf files for multimodal analysis"
        ),
        actions=[
            cl.Action(name="set_expert", payload={"persona": "Expert Coder"}, label="Expert Coder"),
            cl.Action(name="set_planner", payload={"persona": "Task Planner"}, label="Task Planner"),
            cl.Action(name="set_writer", payload={"persona": "Creative Writer"}, label="Creative Writer"),
            cl.Action(name="show_examples", payload={}, label="Show Prompt Ideas"),
        ],
    ).send()


@cl.on_settings_update
async def on_settings_update(settings: Dict[str, object]) -> None:
    persona = str(settings.get("persona_setting", cl.user_session.get("persona", "Expert Coder")))
    style = str(settings.get("response_style", cl.user_session.get("response_style", "Auto Router")))
    temp = float(settings.get("temperature", cl.user_session.get("temperature", 0.2)))

    if persona in PERSONAS:
        cl.user_session.set("persona", persona)
    if style in MODEL_STYLE_TO_TASK:
        cl.user_session.set("response_style", style)
    cl.user_session.set("temperature", temp)

    await cl.Message(
        content=f"Settings updated: persona=`{cl.user_session.get('persona')}`, strategy=`{cl.user_session.get('response_style')}`, creativity=`{cl.user_session.get('temperature')}`"
    ).send()


async def _handle_persona_action(action: cl.Action) -> None:
    persona = action.payload.get("persona", "Expert Coder")
    if persona in PERSONAS:
        cl.user_session.set("persona", persona)
        await cl.Message(content=f"Persona switched to: {persona}").send()


@cl.action_callback("set_expert")
async def on_set_expert(action: cl.Action) -> None:
    await _handle_persona_action(action)


@cl.action_callback("set_planner")
async def on_set_planner(action: cl.Action) -> None:
    await _handle_persona_action(action)


@cl.action_callback("set_writer")
async def on_set_writer(action: cl.Action) -> None:
    await _handle_persona_action(action)


@cl.action_callback("show_examples")
async def on_show_examples(_: cl.Action) -> None:
    await cl.Message(
        content=(
            "**Prompt ideas**\n"
            "- Refactor this function for readability and performance.\n"
            "- Generate a release checklist from this changelog.\n"
            "- Explain this stack trace and propose a patch.\n"
            "- Review this architecture and list tradeoffs.\n"
            "- Summarize this PDF and produce action items."
        )
    ).send()


@cl.on_message
async def on_message(message: cl.Message) -> None:
    text = (message.content or "").strip()
    if not text and not message.elements:
        await cl.Message(content="Please provide a message or upload a file.").send()
        return

    if text.startswith("/persona"):
        _, _, raw_persona = text.partition(" ")
        persona = raw_persona.strip()
        if persona not in PERSONAS:
            await cl.Message(
                content=f"Unknown persona. Choose one of: {', '.join(PERSONAS.keys())}"
            ).send()
            return
        cl.user_session.set("persona", persona)
        await cl.Message(content=f"Persona switched to: {persona}").send()
        return

    if text.startswith("/index"):
        _, _, folder = text.partition(" ")
        folder = folder.strip()
        if not folder:
            await cl.Message(content="Usage: /index <folder_path>").send()
            return

        indexer: CodeIndexer = cl.user_session.get("code_indexer")
        try:
            stats = indexer.index_directory(folder)
            cl.user_session.set("workspace_path", folder)
            await cl.Message(
                content=(
                    "Indexing complete.\n"
                    f"- Files indexed: {stats['files_indexed']}\n"
                    f"- Chunks created: {stats['chunks_created']}"
                )
            ).send()
        except Exception as exc:  # noqa: BLE001
            await cl.Message(content=f"Indexing failed: {exc}").send()
        return

    if text == "/status":
        llm_manager: LLMManager = cl.user_session.get("llm_manager")
        persona = cl.user_session.get("persona", "Expert Coder")
        response_style = cl.user_session.get("response_style", "Auto Router")
        temperature = cl.user_session.get("temperature", 0.2)
        workspace_path = cl.user_session.get("workspace_path")
        status = llm_manager.get_runtime_status()

        await cl.Message(
            content=(
                "**OmniMind Runtime Status**\n"
                f"- Persona: `{persona}`\n"
                f"- Strategy: `{response_style}`\n"
                f"- Creativity: `{temperature}`\n"
                f"- Indexed workspace: `{workspace_path or 'not set'}`\n"
                f"- Last route task: `{status['last_task_type'] or 'none yet'}`\n"
                f"- Last model used: `{status['last_used_model'] or 'none yet'}`\n"
                "- Configured model map:\n"
                f"  - quick: `{status['quick_model']}`\n"
                f"  - quick fallback: `{status['quick_fallback_model']}`\n"
                f"  - complex: `{status['complex_model']}`\n"
                f"  - complex fallback: `{status['complex_fallback_model']}`\n"
                f"  - multimodal: `{status['multimodal_model']}`\n"
                f"- API key status: Groq=`{status['groq_key_configured']}`, Gemini=`{status['gemini_key_configured']}`"
            )
        ).send()
        return

    llm_manager: LLMManager = cl.user_session.get("llm_manager")
    indexer: CodeIndexer = cl.user_session.get("code_indexer")
    persona: str = cl.user_session.get("persona", "Expert Coder")
    response_style: str = cl.user_session.get("response_style", "Auto Router")
    temperature: float = float(cl.user_session.get("temperature", 0.2))
    history: List[Dict[str, str]] = cl.user_session.get("messages", [])

    has_image = False
    has_document = False
    file_context = ""

    if message.elements:
        for el in message.elements:
            # Chainlit file/image elements expose a path once uploaded.
            file_path = getattr(el, "path", None)
            mime = (getattr(el, "mime", "") or "").lower()
            if not file_path:
                continue
            try:
                if "image" in mime or str(file_path).lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
                    has_image = True
                    file_context += f"\nImage provided by user: {file_path}"
                elif "pdf" in mime or str(file_path).lower().endswith(".pdf"):
                    has_document = True
                    pdf_text = _read_pdf_text(file_path)
                    if pdf_text:
                        file_context += f"\nPDF content excerpt:\n{pdf_text[:12000]}"
                else:
                    raw = Path(file_path).read_text(encoding="utf-8", errors="ignore")
                    file_context += f"\nFile {Path(file_path).name}:\n{raw[:8000]}"
            except Exception:
                continue

    rag_context = ""
    if text:
        try:
            retrieved_docs = indexer.retrieve(text, top_k=5)
            rag_context = indexer.format_retrieved_context(retrieved_docs)
        except Exception:
            rag_context = ""

    system_prompt = _build_system_prompt(persona=persona, rag_context=rag_context + file_context)
    outgoing_messages = [{"role": "system", "content": system_prompt}, *history]
    if text:
        outgoing_messages.append({"role": "user", "content": text})
    elif file_context:
        outgoing_messages.append(
            {
                "role": "user",
                "content": "Analyze the uploaded content and provide a useful response.",
            }
        )

    task_type: Optional[TaskType] = MODEL_STYLE_TO_TASK.get(response_style)
    if has_image or has_document:
        task_type = TaskType.MULTIMODAL
    elif task_type is None:
        task_type = llm_manager.router.infer_task_type(text)

    response_msg = cl.Message(content="")
    await response_msg.send()

    full_response = ""
    try:
        for token in llm_manager.stream_chat(
            outgoing_messages,
            task_type=task_type,
            temperature=temperature,
        ):
            full_response += token
            await response_msg.stream_token(token)
    except Exception as exc:  # noqa: BLE001
        response_msg.content = f"Model request failed: {exc}"
        await response_msg.update()
        return

    response_msg.content = full_response
    await response_msg.update()

    if text:
        history.append({"role": "user", "content": text})
    else:
        history.append({"role": "user", "content": "Uploaded files for analysis."})
    history.append({"role": "assistant", "content": full_response})
    cl.user_session.set("messages", history[-20:])

# --- FastAPI Endpoints for Custom Frontend ---

db = Database()

class ChatRequest(BaseModel):
    messages: List[Dict[str, Any]]
    settings: Dict[str, Any]
    thread_id: str

class ThreadCreate(BaseModel):
    id: str
    title: str

class MessageCreate(BaseModel):
    id: str
    thread_id: str
    role: str
    content: str
    timestamp: str

@cl.server.app.get("/api/threads")
async def get_threads():
    return db.get_threads()

@cl.server.app.post("/api/threads")
async def create_thread(thread: ThreadCreate):
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    db.create_thread(thread.id, thread.title, now)
    return {"status": "ok"}

@cl.server.app.get("/api/threads/{thread_id}/messages")
async def get_messages(thread_id: str):
    return db.get_messages(thread_id)

@cl.server.app.post("/api/messages")
async def save_message(message: MessageCreate):
    # This endpoint allows the frontend to explicitly save messages if needed
    db.add_message(message.id, message.thread_id, message.role, message.content, message.timestamp)
    db.update_thread_timestamp(message.thread_id, message.timestamp)
    return {"status": "ok"}

@cl.server.app.post("/api/chat")
async def api_chat(req: ChatRequest):
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    user_msg = req.messages[-1]
    
    # Optionally save user message
    db.add_message(
        message_id=user_msg.get("id") or str(uuid.uuid4()), 
        thread_id=req.thread_id, 
        role="user", 
        content=user_msg.get("content", ""), 
        timestamp=now
    )
    db.update_thread_timestamp(req.thread_id, now)

    llm_manager = LLMManager()
    
    # Strip frontend-specific fields like id, timestamp before passing to LiteLLM
    clean_messages = [{"role": m["role"], "content": m["content"]} for m in req.messages]

    task_type = None
    response_style = req.settings.get("response_style", "Auto Router")
    if response_style in MODEL_STYLE_TO_TASK:
        task_type = MODEL_STYLE_TO_TASK[response_style]
    
    temperature = req.settings.get("temperature", 0.2)

    async def stream_generator():
        full_response = ""
        assistant_msg_id = str(uuid.uuid4())
        
        try:
            for chunk in llm_manager.api_stream_chat(
                messages=clean_messages,
                task_type=task_type,
                temperature=temperature
            ):
                yield chunk
                
                # Extract token content to construct full response for database
                if chunk.startswith("data: "):
                    data_str = chunk[6:].strip()
                    if data_str != "[DONE]":
                        try:
                            data = json.loads(data_str)
                            if data.get("type") == "token":
                                full_response += data.get("content", "")
                        except json.JSONDecodeError:
                            pass
        finally:
            # Save assistant message to DB after streaming is done
            if full_response:
                end_time = datetime.datetime.now(datetime.timezone.utc).isoformat()
                db.add_message(
                    message_id=assistant_msg_id,
                    thread_id=req.thread_id,
                    role="assistant",
                    content=full_response,
                    timestamp=end_time
                )
                db.update_thread_timestamp(req.thread_id, end_time)

    return StreamingResponse(stream_generator(), media_type="text/event-stream")
